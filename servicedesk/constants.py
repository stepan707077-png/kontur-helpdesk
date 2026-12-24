"""Единые справочники модуля учёта заявок."""

STATUSES = ("new", "in_progress", "waiting", "resolved", "closed")
PRIORITIES = ("low", "medium", "high", "critical")
STAFF_ROLES = ("admin", "agent")

STATUS_LABELS = {
    "new": "Новая",
    "in_progress": "В работе",
    "waiting": "Ожидает ответа",
    "resolved": "Решена",
    "closed": "Закрыта",
}

PRIORITY_LABELS = {
    "low": "Низкий",
    "medium": "Средний",
    "high": "Высокий",
    "critical": "Критический",
}

ROLE_LABELS = {
    "admin": "Администратор",
    "agent": "Специалист поддержки",
    "user": "Сотрудник",
}
