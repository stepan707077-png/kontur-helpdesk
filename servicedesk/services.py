"""Бизнес-логика модуля учёта заявок."""

from datetime import datetime
from typing import Optional
from sqlalchemy import or_, desc, func
from sqlalchemy.orm import Query

from . import db
from .models import User, Request, Comment, StatusHistory, RequestStatus, UserRole
from .constants import STATUSES, PRIORITIES


def get_requests_paginated(
    page: int = 1,
    per_page: int = 15,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    assignee_id: Optional[int] = None,
    author_id: Optional[int] = None,
    search: Optional[str] = None,
    current_user: Optional[User] = None,
) -> dict:
    """Получить пагинированный список заявок с фильтрами."""
    query: Query = Request.query

    # Ограничение видимости для обычных сотрудников
    if current_user and not current_user.is_staff():
        query = query.filter(Request.author_id == current_user.id)

    # Фильтры
    if status:
        query = query.filter(Request.status == status)
    if priority:
        query = query.filter(Request.priority == priority)
    if category:
        query = query.filter(Request.category == category)
    if assignee_id:
        query = query.filter(Request.assignee_id == assignee_id)
    if author_id:
        query = query.filter(Request.author_id == author_id)
    if search:
        search_term = f"%{search}%"
        query = query.filter(or_(
            Request.title.ilike(search_term),
            Request.description.ilike(search_term),
        ))

    # Сортировка: новые и приоритетные выше
    query = query.order_by(
        desc(Request.priority == "critical"),
        desc(Request.priority == "high"),
        desc(Request.priority == "medium"),
        desc(Request.created_at),
    )

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return {
        "items": [req.to_dict() for req in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev,
    }


def get_request_by_id(request_id: int, current_user: Optional[User] = None) -> Optional[Request]:
    """Получить заявку по ID с проверкой прав доступа."""
    request = Request.query.get(request_id)
    if not request:
        return None

    if current_user and not current_user.is_staff() and request.author_id != current_user.id:
        return None

    return request


def create_request(
    title: str,
    description: str,
    category: str,
    priority: str,
    author: User,
) -> Request:
    """Создать новую заявку."""
    request = Request(
        title=title,
        description=description,
        category=category,
        priority=priority,
        status=RequestStatus.NEW,
        author=author,
    )
    db.session.add(request)
    db.session.flush()

    # История статуса
    history = StatusHistory(
        request=request,
        old_status=None,
        new_status=RequestStatus.NEW,
        changed_by=author,
        comment="Заявка создана",
    )
    db.session.add(history)
    db.session.commit()
    return request


def update_request_status(
    request: Request,
    new_status: str,
    changed_by: User,
    comment: Optional[str] = None,
) -> Request:
    """Обновить статус заявки с записью в историю."""
    old_status = request.status
    if old_status.value == new_status:
        return request

    request.status = RequestStatus(new_status)
    request.updated_at = datetime.utcnow()

    if new_status == RequestStatus.RESOLVED.value:
        request.resolved_at = datetime.utcnow()
    elif new_status == RequestStatus.CLOSED.value:
        request.closed_at = datetime.utcnow()

    history = StatusHistory(
        request=request,
        old_status=old_status,
        new_status=RequestStatus(new_status),
        changed_by=changed_by,
        comment=comment,
    )
    db.session.add(history)
    db.session.commit()
    return request


def assign_request(request: Request, assignee: Optional[User], changed_by: User) -> Request:
    """Назначить исполнителя заявки."""
    request.assignee = assignee
    request.updated_at = datetime.utcnow()
    if assignee and request.status == RequestStatus.NEW:
        request.status = RequestStatus.IN_PROGRESS
        history = StatusHistory(
            request=request,
            old_status=RequestStatus.NEW,
            new_status=RequestStatus.IN_PROGRESS,
            changed_by=changed_by,
            comment=f"Назначен исполнитель: {assignee.full_name}",
        )
        db.session.add(history)
    db.session.commit()
    return request


def add_comment(
    request: Request,
    author: User,
    content: str,
    is_internal: bool = False,
) -> Comment:
    """Добавить комментарий к заявке."""
    comment = Comment(
        request=request,
        author=author,
        content=content,
        is_internal=is_internal,
    )
    db.session.add(comment)
    request.updated_at = datetime.utcnow()
    db.session.commit()
    return comment


def get_dashboard_stats(current_user: Optional[User] = None) -> dict:
    """Получить статистику для дашборда."""
    base_query = Request.query
    if current_user and not current_user.is_staff():
        base_query = base_query.filter(Request.author_id == current_user.id)

    total = base_query.count()
    by_status = dict(
        base_query.with_entities(Request.status, func.count(Request.id))
        .group_by(Request.status)
        .all()
    )
    by_priority = dict(
        base_query.with_entities(Request.priority, func.count(Request.id))
        .group_by(Request.priority)
        .all()
    )
    by_category = dict(
        base_query.with_entities(Request.category, func.count(Request.id))
        .group_by(Request.category)
        .all()
    )

    # Мои заявки (если сотрудник)
    my_open = 0
    if current_user:
        my_open = Request.query.filter(
            Request.author_id == current_user.id,
            Request.status.in_([RequestStatus.NEW, RequestStatus.IN_PROGRESS, RequestStatus.WAITING]),
        ).count()

    return {
        "total": total,
        "by_status": {k.value if hasattr(k, "value") else k: v for k, v in by_status.items()},
        "by_priority": {k.value if hasattr(k, "value") else k: v for k, v in by_priority.items()},
        "by_category": by_category,
        "my_open": my_open,
    }


def get_categories() -> list:
    """Получить список используемых категорий."""
    categories = Request.query.with_entities(Request.category).distinct().all()
    return sorted([c[0] for c in categories if c[0]])


def get_staff_users() -> list:
    """Получить список сотрудников поддержки для назначения."""
    return User.query.filter(
        User.role.in_([UserRole.ADMIN, UserRole.AGENT]),
        User.is_active == True,
    ).order_by(User.full_name).all()
