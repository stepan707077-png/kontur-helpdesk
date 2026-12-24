# -*- coding: utf-8 -*-
"""Экспорт Flask-приложения «Контур» в статические HTML-страницы для GitHub Pages.

Запуск из корня проекта:  python tools/export_static.py
Результат: папка site/ (index.html + страницы + static/).
Каждая страница рендерится приложением для конкретного «демо-пользователя»,
поэтому права доступа (сотрудник/специалист/администратор) и данные
соответствуют реальной логике сервиса. Навигация в статике — ссылки на .html.
"""
import os
import re
import shutil
import sys
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# отдельная копия БД для экспорта, чтобы не портить рабочие данные
EXPORT_DB_DIR = os.path.join(ROOT, ".export_db")
if os.path.isdir(EXPORT_DB_DIR):
    shutil.rmtree(EXPORT_DB_DIR)
os.makedirs(EXPORT_DB_DIR, exist_ok=True)

import servicedesk.__main__ as sdmain  # noqa: E402
sdmain.DB_PATH = os.path.join(EXPORT_DB_DIR, "kontur.db")

from servicedesk.models import db, User  # noqa: E402
from servicedesk.routes import bp  # noqa: E402
from servicedesk.routes import get_current_user, get_categories as _get_categories  # noqa: E402
from servicedesk.routes import get_staff_users as _get_staff_users  # noqa: E402

from flask import Flask, request as flask_request  # noqa: E402
from flask import g  # noqa: E402
from servicedesk.constants import ROLE_LABELS, STATUS_LABELS, PRIORITY_LABELS  # noqa: E402

app = Flask(
    __name__,
    template_folder=os.path.join(ROOT, "servicedesk", "templates"),
    static_folder=os.path.join(ROOT, "servicedesk", "static"),
    static_url_path="/static",
)
app.config["SECRET_KEY"] = "static-export"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + sdmain.DB_PATH.replace("\\", "/")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["TESTING"] = True
db.init_app(app)
app.register_blueprint(bp)

# ── Совместимость для экспорта: шаблоны ждут объекты-атрибуты, как ORM, ──
from servicedesk import services as sd_services  # noqa: E402
from servicedesk.models import Request as _Request, User as _User  # noqa: E402

_orig_get_requests = sd_services.get_requests_paginated
_orig_get_request = sd_services.get_request_by_id


class _List(list):
    """Список ORM-объектов, который не ломается при обращении .items как метода."""
    def items(self, *a, **k):
        return self

    def __call__(self):
        return self


class _ItemsAttr(_List):
    """Результат pagination.items — список; при вызове возвращает себя (dict.items())."""
    def __call__(self, *a, **k):
        return self


class _Pagination(dict):
    def __getattr__(self, k):
        if k in self:
            v = self[k]
            if k == "items":
                return _ItemsAttr(v)
            return _Pagination(v) if isinstance(v, dict) else v
        raise AttributeError(k)

    def __getattribute__(self, k):
        if k in self:
            v = self[k]
            if k == "items":
                return _ItemsAttr(v)
        return dict.__getattribute__(self, k)


def _wrap_pagination(**kw):
    d = dict(_orig_get_requests(**kw))
    d["items"] = _ItemsAttr(_Request.query.get(i["id"]) for i in d["items"])
    return _Pagination(d)


def _get_request_by_id(request_id, current_user=None):
    r = _orig_get_request(request_id, current_user)
    if r is None:
        return None
    return _Request.query.get(r.id)


class _CountList(list):
    def __len__(self):
        return list.__len__(self)


class _CountList(list):
    def __len__(self):
        return list.__len__(self)


class _Proxy:
    """Прокси к ORM-объекту: relationship'ы, которые не поддерживают len()/
    итерацию (AppenderQuery), подменяются списками для шаблонов."""

    def __init__(self, obj):
        object.__setattr__(self, "_obj", obj)

    def __getattr__(self, name):
        v = getattr(object.__getattribute__(self, "_obj"), name)
        if type(v).__name__ in ("AppenderQuery", "InstrumentedList"):
            return _CountList(v)
        return v

    def __getitem__(self, k):
        return _Proxy(object.__getattribute__(self, "_obj")[k])

    def __iter__(self):
        return iter(object.__getattribute__(self, "_obj"))

    def __len__(self):
        return len(object.__getattribute__(self, "_obj"))

    def __bool__(self):
        return bool(object.__getattribute__(self, "_obj"))

    def __eq__(self, other):
        o = getattr(other, "_obj", other)
        return object.__getattribute__(self, "_obj") == o

    def __repr__(self):
        return repr(object.__getattribute__(self, "_obj"))

    def __str__(self):
        return str(object.__getattribute__(self, "_obj"))

    def __html__(self):
        return str(self)


class _Undefined:
    def __getattr__(self, k):
        return self

    def __bool__(self):
        return False

    def __call__(self, *a, **k):
        return self

    def __str__(self):
        return ""

    def __repr__(self):
        return "<Undefined>"

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0


from servicedesk.routes import request_view as _orig_request_view  # noqa: E402


def _request_view(request_id):
    from flask import render_template
    from servicedesk.routes import get_current_user
    user = get_current_user()
    req = _Request.query.get(request_id)
    if req is None:
        return _orig_request_view(request_id)
    if user and not user.is_staff() and req.author_id != user.id:
        return _orig_request_view(request_id)
    ctx = dict(
        request=_Proxy(req),
        status_labels=STATUS_LABELS,
        priority_labels=PRIORITY_LABELS,
        role_labels=ROLE_LABELS,
        statuses=list(STATUS_LABELS.keys()),
        priorities=list(PRIORITY_LABELS.keys()),
        user=_Proxy(user) if user else None,
        staff=_get_staff_users_proxy(),
        get_flashed_messages=lambda *a, **k: [],
    )
    return render_template("requests/view.html", **ctx)


app.view_functions["servicedesk.request_view"] = _request_view



sd_services.get_requests_paginated = _wrap_pagination
sd_services.get_request_by_id = _get_request_by_id
import servicedesk.routes as _routes  # noqa: E402
_routes.get_requests_paginated = _wrap_pagination
_routes.get_request_by_id = _get_request_by_id


class _SimpleObj:
    """Обёртка для ORM-строки: даёт доступ к полям как к атрибутам и словарю."""

    def __init__(self, obj):
        object.__setattr__(self, "_o", obj)

    def __getattr__(self, k):
        try:
            return getattr(object.__getattribute__(self, "_o"), k)
        except AttributeError:
            pass
        o = object.__getattribute__(self, "_o")
        if hasattr(o, "keys"):
            try:
                return o[k]
            except Exception:
                pass
        raise AttributeError(k)

    def __getitem__(self, k):
        return _SimpleObj(object.__getattribute__(self, "_o")[k])

    def __iter__(self):
        return iter(object.__getattribute__(self, "_o"))

    def __len__(self):
        return len(object.__getattribute__(self, "_o"))

    def __str__(self):
        return str(object.__getattribute__(self, "_o"))

    def __repr__(self):
        return repr(object.__getattribute__(self, "_o"))


def _get_staff_users_proxy():
    return [_SimpleObj(x) for x in _get_staff_users()]


def _get_categories_proxy():
    return [_SimpleObj(x) for x in _get_categories()]


app.jinja_env.globals["get_categories"] = _get_categories_proxy
app.jinja_env.globals["get_staff_users"] = _get_staff_users_proxy


@app.template_filter("nl2br")
def _nl2br(s):
    from markupsafe import Markup, escape
    return Markup("<br>".join(str(escape(s)).split("\n")))


@app.context_processor
def export_context():
    """Контекст, который в приложении подставляет before_request (см. routes.py)."""
    from servicedesk.routes import get_current_user
    user = None
    try:
        user = get_current_user()
    except Exception:
        user = None
    return dict(
        user=user,
        role_labels=ROLE_LABELS,
        status_labels=STATUS_LABELS,
        priority_labels=PRIORITY_LABELS,
    )

SITE = os.path.join(ROOT, "site")
if os.path.isdir(SITE):
    shutil.rmtree(SITE)
os.makedirs(SITE, exist_ok=True)


def page_name(path, query=""):
    """URL приложения -> имя html-файла."""
    if path == "/" or path == "/dashboard":
        base = "dashboard"
    elif path == "/login":
        base = "login"
    elif path == "/requests":
        base = "requests"
    elif path == "/requests/new":
        base = "request_new"
    elif path.startswith("/requests/"):
        base = "request_" + path.split("/")[2]
    else:
        base = re.sub(r"[^a-zA-Z0-9]+", "_", path).strip("_") or "index"
    q = parse_qs(query)
    if q.get("status"):
        base += "__status_" + q["status"][0]
    if q.get("priority"):
        base += "__priority_" + q["priority"][0]
    if q.get("assignee_id"):
        base += "__assignee_" + q["assignee_id"][0]
    if q.get("period"):
        base += "__period_" + q["period"][0]
    if q.get("page"):
        base += "__page_" + q["page"][0]
    return base + ".html"


def rewrite_html(html):
    html = html.replace('href="/static/', 'href="static/')
    html = html.replace("href='/static/", "href='static/")
    html = html.replace('src="/static/', 'src="static/')
    html = html.replace("src='/static/", "src='static/")

    def repl(m):
        attr, quote, url = m.group(1), m.group(2), m.group(3)
        if url.startswith(("http://", "https://", "#", "mailto:", "javascript:", "data:")):
            return m.group(0)
        if not url.startswith("/"):
            return m.group(0)
        pu = urlparse(url)
        return "%s=%s%s%s" % (attr, quote, page_name(pu.path or "/", pu.query), quote)

    html = re.sub(r'(href|action)=(["\'])(/[^"\']*)\2', repl, html)

    def repl_src(m):
        attr, quote, url = m.group(1), m.group(2), m.group(3)
        if url.startswith(("http://", "https://", "data:", "static/", "/static/")):
            return m.group(0)
        if not url.startswith("/"):
            return m.group(0)
        pu = urlparse(url)
        return "%s=%s%s%s" % (attr, quote, page_name(pu.path or "/", pu.query), quote)

    html = re.sub(r'(src)=(["\'])(/[^"\']*)\2', repl_src, html)

    # В статичной версии формы с методом POST понижаем до GET, чтобы GitHub Pages
    # (который отдаёт 405 на POST к статике) не ругался, и отправка вела на
    # подготовленную страницу https://.../index.html или /dashboard.html.
    html = re.sub(r'<form([^>]*?)method=["\']POST["\']([^>]*?)>',
                  lambda m: '<form' + m.group(1) + 'method="GET"' + m.group(2) + '>',
                  html, flags=re.I)
    # форма входа в статичной сборке ведёт на дашборд
    html = html.replace('action="login.html"', 'action="dashboard.html"')
    # фильтры на статике не ищем — отправка ведёт обратно на общий список
    html = html.replace('<form method="GET" class="filters-form" id="filtersForm">',
                        '<form method="GET" class="filters-form" id="filtersForm" action="requests.html">')
    return html


def fetch_as(user, path, query=""):
    url = path + ("?" + query if query else "")
    with app.test_client() as c:
        with c.session_transaction() as s:
            if user:
                s["user_id"] = user.id
        r = c.get(url, follow_redirects=False)
        return r


def save(name, body):
    body = rewrite_html(body)
    with open(os.path.join(SITE, name), "w", encoding="utf-8") as f:
        f.write(body)


ROLE_DASHBOARD = {
    "admin": "dashboard.html",
    "agent": "dashboard__agent.html",
    "user": "dashboard__user.html",
}


def placeholder_page(target, title):
    return ('<!doctype html><html lang="ru"><head><meta charset="utf-8">'
            '<title>%s — Контур</title>'
            '<meta http-equiv="refresh" content="0; url=%s">'
            '<link rel="stylesheet" href="static/css/app.css"></head>'
            '<body class="login-page"><div class="login-card" style="text-align:center">'
            '<h2 style="color:#22c55e">%s</h2><p style="color:#94a3b8">Это демо-версия интерфейса. '
            '<a href="%s">Перейти дальше &#8594;</a></p></div></body></html>') % (
                title, target, title, target)


def build_login_page():
    """Статичная страница входа: форма + подстановка логина/пароля по клику
    на демо-доступ, вход ведёт на дашборд (статичная демо-версия)."""
    with app.app_context():
        html = fetch_as(None, "/login").get_data(as_text=True)
    html = html.replace(
        '<form method="POST" action="login.html" class="login-form" novalidate>',
        '<form method="GET" action="dashboard.html" class="login-form" novalidate>')
    html = html.replace("</body>", DEMO_JS.replace("SCRIPT_OPEN", "<script>").replace("SCRIPT_CLOSE", "</script>") + "</body>")
    return html


DEMO_JS = """<script>
(function () {
  var f = document.querySelector('.login-form');
  if (!f) return;
  var u = f.querySelector('input[name=username]'), p = f.querySelector('input[name=password]');
  var btn = f.querySelector('button[type=submit], input[type=submit]');
  document.querySelectorAll('.demo-user').forEach(function (el) {
    el.style.cursor = 'pointer';
    el.addEventListener('click', function () {
      if (u) u.value = el.dataset.username || '';
      if (p) p.value = el.dataset.password || '';
      if (btn) btn.click();
    });
  });
  f.addEventListener('submit', function (ev) {
    ev.preventDefault();
    window.location.href = 'dashboard.html';
  });
})();
</script>"""


def main():
    with app.app_context():
        db.create_all()
        sdmain.seed_demo_data()

        admin = User.query.filter_by(username="admin").first()
        agent = User.query.filter_by(username="petrov").first()
        user = User.query.filter_by(username="ivanov_buh").first()
        roles = (("admin", admin), ("agent", agent), ("user", user))
        _get_staff_users()  # прогреваем кеш staff для статусов/исполнителей

        # дашборд: index = дашборд администратора; для других ролей — свои файлы
        r = fetch_as(admin, "/")
        save("index.html", r.get_data(as_text=True))
        save("dashboard.html", r.get_data(as_text=True))
        save("dashboard__agent.html",
             fetch_as(agent, "/").get_data(as_text=True))
        save("dashboard__user.html",
             fetch_as(user, "/").get_data(as_text=True))

        # страница входа (гость) с демо-доступами
        save("login.html", build_login_page())
        save("logout.html", placeholder_page("login.html", "Выход"))

        # заявки: списки, фильтры, форма создания и карточки для всех ролей
        for who, u in roles:
            queries = ["", "status=new", "status=in_progress", "priority=critical",
                       "assignee_id=%d" % u.id, "page=2"]
            for q in queries:
                r = fetch_as(u, "/requests", q)
                if r.status_code == 200:
                    save(page_name("/requests", q), r.get_data(as_text=True))
            r = fetch_as(u, "/requests/new")
            if r.status_code == 200:
                save(page_name("/requests/new"), r.get_data(as_text=True))
            for req in _Request.query.all():
                r = fetch_as(u, "/requests/%d" % req.id)
                if r.status_code == 200:
                    save(page_name("/requests/%d" % req.id), r.get_data(as_text=True))
                else:
                    save(page_name("/requests/%d" % req.id),
                         placeholder_page(ROLE_DASHBOARD[who], "Нет доступа"))

        # страницы дашборда с периодами (ссылки на ?period=N)
        for who, u in roles:
            for period in ("3", "6", "12"):
                r = fetch_as(u, "/", "period=" + period)
                if r.status_code == 200:
                    save(page_name("/", "period=" + period), r.get_data(as_text=True))

        # статика
        shutil.copytree(os.path.join(ROOT, "servicedesk", "static"),
                        os.path.join(SITE, "static"), dirs_exist_ok=True)

        with open(os.path.join(SITE, "index.html"), encoding="utf-8") as f:
            first = f.read()
        if "Контур" not in first:
            print("WARN: index.html не содержит 'Контур'")

    shutil.rmtree(EXPORT_DB_DIR, ignore_errors=True)
    print("static site exported to", SITE, "files:", len(os.listdir(SITE)))


if __name__ == "__main__":
    main()
