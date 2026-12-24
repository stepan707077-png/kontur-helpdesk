"""Маршруты веб-интерфейса и REST API."""

from datetime import datetime
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    session,
)
from werkzeug.security import check_password_hash

from . import db
from .models import User, Request, RequestStatus, RequestPriority, UserRole
from .services import (
    get_requests_page,
    get_requests_paginated,
    get_request_by_id,
    get_recent_requests,
    create_request,
    update_request_status,
    assign_request,
    add_comment,
    get_dashboard_stats,
    get_categories,
    get_staff_users,
)
from .constants import STATUSES, PRIORITIES, STATUS_LABELS, PRIORITY_LABELS, ROLE_LABELS

bp = Blueprint("servicedesk", __name__)


# ─── Аутентификация ────────────────────────────────────────────────

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password) and user.is_active:
            session["user_id"] = user.id
            user.last_login = datetime.utcnow()
            db.session.commit()
            flash("Добро пожаловать!", "success")
            return redirect(url_for("servicedesk.dashboard"))

        flash("Неверные учётные данные", "danger")

    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("servicedesk.login"))


def get_current_user() -> User | None:
    """Получить текущего пользователя из сессии."""
    user_id = session.get("user_id")
    if user_id:
        return User.query.get(user_id)
    return None


def require_auth(f):
    """Декоратор: требовать аутентификацию."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if not get_current_user():
            return redirect(url_for("servicedesk.login", next=request.url))
        return f(*args, **kwargs)

    return decorated


def require_staff(f):
    """Декоратор: требовать права сотрудника поддержки."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user or not user.is_staff():
            flash("Недостаточно прав", "danger")
            return redirect(url_for("servicedesk.dashboard"))
        return f(*args, **kwargs)

    return decorated


# ─── Веб-интерфейс ────────────────────────────────────────────────

@bp.route("/")
@require_auth
def dashboard():
    user = get_current_user()
    stats = get_dashboard_stats(user)
    recent_requests = get_recent_requests(user, 5)
    return render_template(
        "dashboard.html", stats=stats, user=user, recent_requests=recent_requests
    )


@bp.route("/requests")
@require_auth
def requests_list():
    user = get_current_user()

    # Параметры фильтрации
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status")
    priority = request.args.get("priority")
    category = request.args.get("category")
    assignee_id = request.args.get("assignee_id", type=int)
    author_id = request.args.get("author_id", type=int)
    search = request.args.get("search")

    # Обычные пользователи видят только свои заявки
    if not user.is_staff():
        author_id = user.id
        assignee_id = None

    data = get_requests_page(
        page=page,
        status=status,
        priority=priority,
        category=category,
        assignee_id=assignee_id,
        author_id=author_id,
        search=search,
        current_user=user,
    )

    categories = get_categories()
    staff = get_staff_users() if user.is_staff() else []

    return render_template(
        "requests/list.html",
        pagination=data,
        categories=categories,
        staff=staff,
        priorities=PRIORITIES,
        filters={
            "status": status,
            "priority": priority,
            "category": category,
            "assignee_id": assignee_id,
            "author_id": author_id,
            "search": search,
        },
        status_labels=STATUS_LABELS,
        priority_labels=PRIORITY_LABELS,
        user=user,
    )


@bp.route("/requests/new", methods=["GET", "POST"])
@require_auth
def request_new():
    user = get_current_user()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        priority = request.form.get("priority", "medium")

        if not title or not description or not category:
            flash("Заполните все обязательные поля", "danger")
        else:
            req = create_request(title, description, category, priority, user)
            flash(f"Заявка №{req.id} успешно создана", "success")
            return redirect(url_for("servicedesk.request_view", request_id=req.id))

    categories = get_categories()
    return render_template(
        "requests/new.html",
        categories=categories,
        priorities=PRIORITIES,
        priority_labels=PRIORITY_LABELS,
        user=user,
    )


@bp.route("/requests/<int:request_id>")
@require_auth
def request_view(request_id):
    user = get_current_user()
    req = get_request_by_id(request_id, user)

    if not req:
        flash("Заявка не найдена", "danger")
        return redirect(url_for("servicedesk.requests_list"))

    return render_template(
        "requests/view.html",
        request=req,
        status_labels=STATUS_LABELS,
        priority_labels=PRIORITY_LABELS,
        role_labels=ROLE_LABELS,
        user=user,
        statuses=STATUSES,
        priorities=PRIORITIES,
        staff_users=get_staff_users() if user.is_staff() else [],
    )


@bp.route("/requests/<int:request_id>/status", methods=["POST"])
@require_auth
def request_change_status(request_id):
    user = get_current_user()
    req = get_request_by_id(request_id, user)

    if not req:
        flash("Заявка не найдена", "danger")
        return redirect(url_for("servicedesk.requests_list"))

    new_status = request.form.get("status")
    comment = request.form.get("comment", "").strip()

    if new_status not in STATUSES:
        flash("Недопустимый статус", "danger")
    else:
        # Проверка прав: только исполнитель или админ может менять статус
        if not user.is_staff() and req.author_id != user.id:
            flash("Недостаточно прав", "danger")
        else:
            update_request_status(req, new_status, user, comment)
            flash("Статус обновлён", "success")

    return redirect(url_for("servicedesk.request_view", request_id=request_id))


@bp.route("/requests/<int:request_id>/assign", methods=["POST"])
@require_auth
@require_staff
def request_assign(request_id):
    user = get_current_user()
    req = get_request_by_id(request_id, user)

    if not req:
        flash("Заявка не найдена", "danger")
        return redirect(url_for("servicedesk.requests_list"))

    assignee_id = request.form.get("assignee_id", type=int)
    assignee = User.query.get(assignee_id) if assignee_id else None

    assign_request(req, assignee, user)
    flash("Исполнитель назначен" if assignee else "Исполнитель снят", "success")
    return redirect(url_for("servicedesk.request_view", request_id=request_id))


@bp.route("/requests/<int:request_id>/comment", methods=["POST"])
@require_auth
def request_add_comment(request_id):
    user = get_current_user()
    req = get_request_by_id(request_id, user)

    if not req:
        flash("Заявка не найдена", "danger")
        return redirect(url_for("servicedesk.requests_list"))

    content = request.form.get("content", "").strip()
    is_internal = bool(request.form.get("is_internal")) and user.is_staff()

    if not content:
        flash("Комментарий не может быть пустым", "danger")
    else:
        add_comment(req, user, content, is_internal)
        flash("Комментарий добавлен", "success")

    return redirect(url_for("servicedesk.request_view", request_id=request_id))


# ─── REST API ──────────────────────────────────────────────────────

@bp.route("/api/requests", methods=["GET"])
@require_auth
def api_requests_list():
    user = get_current_user()

    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 15, type=int), 100)
    status = request.args.get("status")
    priority = request.args.get("priority")
    category = request.args.get("category")
    search = request.args.get("search")

    if not user.is_staff():
        author_id = user.id
    else:
        author_id = request.args.get("author_id", type=int)

    data = get_requests_paginated(
        page=page,
        per_page=per_page,
        status=status,
        priority=priority,
        category=category,
        author_id=author_id,
        search=search,
        current_user=user,
    )

    return jsonify(data)


@bp.route("/api/requests/<int:request_id>", methods=["GET"])
@require_auth
def api_request_get(request_id):
    user = get_current_user()
    req = get_request_by_id(request_id, user)

    if not req:
        return jsonify({"error": "Not found"}), 404

    return jsonify(req.to_dict(include_relations=True))


@bp.route("/api/requests", methods=["POST"])
@require_auth
def api_request_create():
    user = get_current_user()
    data = request.get_json() or {}

    title = data.get("title", "").strip()
    description = data.get("description", "").strip()
    category = data.get("category", "").strip()
    priority = data.get("priority", "medium")

    if not title or not description or not category:
        return jsonify({"error": "Missing required fields"}), 400

    req = create_request(title, description, category, priority, user)
    return jsonify(req.to_dict(include_relations=True)), 201


@bp.route("/api/stats", methods=["GET"])
@require_auth
def api_stats():
    user = get_current_user()
    stats = get_dashboard_stats(user)
    return jsonify(stats)


@bp.route("/api/categories", methods=["GET"])
@require_auth
def api_categories():
    return jsonify(get_categories())


@bp.route("/api/users/staff", methods=["GET"])
@require_auth
@require_staff
def api_staff():
    staff = get_staff_users()
    return jsonify([u.to_dict() for u in staff])
