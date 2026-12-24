"""Модуль учёта заявок корпоративной ИС «Контур»."""

from .models import db, User, Request, Comment, StatusHistory
from .services import (
    create_request,
    update_request_status,
    assign_request,
    add_comment,
    get_dashboard_stats,
    get_requests_paginated,
    get_request_by_id,
)
from .routes import bp

__all__ = [
    "db",
    "User",
    "Request",
    "Comment",
    "StatusHistory",
    "create_request",
    "update_request_status",
    "assign_request",
    "add_comment",
    "get_dashboard_stats",
    "get_requests_paginated",
    "get_request_by_id",
    "bp",
]
