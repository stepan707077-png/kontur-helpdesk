"""Модели базы данных SQLAlchemy."""

from datetime import datetime
from enum import Enum as PyEnum
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

from .constants import STATUSES, PRIORITIES, STAFF_ROLES

db = SQLAlchemy()


class _StrEnum(str, PyEnum):
    """Строковый Enum: значение совпадает со строкой и печатается как значение."""

    def __str__(self) -> str:
        return self.value


class UserRole(_StrEnum):
    ADMIN = "admin"
    AGENT = "agent"
    USER = "user"


class RequestStatus(_StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WAITING = "waiting"
    RESOLVED = "resolved"
    CLOSED = "closed"


class RequestPriority(_StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class User(db.Model):
    """Пользователь системы."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.Enum(UserRole), default=UserRole.USER, nullable=False)
    department = db.Column(db.String(100))
    position = db.Column(db.String(100))
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login = db.Column(db.DateTime)

    # Отношения
    created_requests = db.relationship(
        "Request",
        foreign_keys="Request.author_id",
        back_populates="author",
        lazy="dynamic",
    )
    assigned_requests = db.relationship(
        "Request",
        foreign_keys="Request.assignee_id",
        back_populates="assignee",
        lazy="dynamic",
    )
    comments = db.relationship("Comment", back_populates="author", lazy="dynamic")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def is_staff(self) -> bool:
        return self.role in (UserRole.ADMIN, UserRole.AGENT)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role.value,
            "department": self.department,
            "position": self.position,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.full_name})>"


class Request(db.Model):
    """Заявка в системе."""

    __tablename__ = "requests"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    priority = db.Column(db.Enum(RequestPriority), default=RequestPriority.MEDIUM, nullable=False)
    status = db.Column(db.Enum(RequestStatus), default=RequestStatus.NEW, nullable=False)

    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    resolved_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)

    # Отношения
    author = db.relationship("User", foreign_keys=[author_id], back_populates="created_requests")
    assignee = db.relationship("User", foreign_keys=[assignee_id], back_populates="assigned_requests")
    comments = db.relationship("Comment", back_populates="request", order_by="Comment.created_at")
    status_history = db.relationship("StatusHistory", back_populates="request", order_by="StatusHistory.created_at")

    def to_dict(self, include_relations: bool = False) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority.value,
            "priority_label": self.priority.value,
            "status": self.status.value,
            "status_label": self.status.value,
            "author_id": self.author_id,
            "assignee_id": self.assignee_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
        }
        if include_relations:
            data["author"] = self.author.to_dict() if self.author else None
            data["assignee"] = self.assignee.to_dict() if self.assignee else None
            data["comments"] = [c.to_dict() for c in self.comments]
            data["status_history"] = [h.to_dict() for h in self.status_history]
        return data

    def __repr__(self) -> str:
        return f"<Request #{self.id} {self.title[:30]}>"


class Comment(db.Model):
    """Комментарий к заявке."""

    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False, nullable=False)

    request_id = db.Column(db.Integer, db.ForeignKey("requests.id"), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Отношения
    request = db.relationship("Request", back_populates="comments")
    author = db.relationship("User", back_populates="comments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content": self.content,
            "is_internal": self.is_internal,
            "request_id": self.request_id,
            "author_id": self.author_id,
            "author": self.author.to_dict() if self.author else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Comment #{self.id} on Request #{self.request_id}>"


class StatusHistory(db.Model):
    """История изменений статуса заявки."""

    __tablename__ = "status_history"

    id = db.Column(db.Integer, primary_key=True)
    old_status = db.Column(db.Enum(RequestStatus), nullable=True)
    new_status = db.Column(db.Enum(RequestStatus), nullable=False)
    changed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    comment = db.Column(db.Text)

    request_id = db.Column(db.Integer, db.ForeignKey("requests.id"), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Отношения
    request = db.relationship("Request", back_populates="status_history")
    changed_by = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "old_status": self.old_status.value if self.old_status else None,
            "new_status": self.new_status.value,
            "changed_by_id": self.changed_by_id,
            "changed_by": self.changed_by.to_dict() if self.changed_by else None,
            "comment": self.comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<StatusHistory #{self.id} Request #{self.request_id}>"
