"""Инициализация приложения и создание демо-данных."""

import os
from flask import Flask
from .models import db, User, Request, RequestStatus, RequestPriority, UserRole
from .constants import STATUSES, PRIORITIES
from .routes import bp

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance", "kontur.db")


def create_app() -> Flask:
    """Фабрика приложения Flask."""
    app = Flask(__name__, instance_relative_config=True)

    # Конфигурация
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Инициализация расширений
    db.init_app(app)

    # Регистрация Blueprint
    app.register_blueprint(bp)

    # Справочники и фильтры для всех шаблонов
    from .constants import STATUS_LABELS, PRIORITY_LABELS, ROLE_LABELS

    app.jinja_env.globals.update(
        role_labels=ROLE_LABELS,
        status_labels=STATUS_LABELS,
        priority_labels=PRIORITY_LABELS,
        statuses=STATUSES,
        priorities=PRIORITIES,
    )

    @app.template_filter("nl2br")
    def nl2br_filter(value):
        from markupsafe import Markup, escape
        return Markup("<br>".join(str(escape(value)).split("\n")))

    @app.context_processor
    def inject_labels():
        return {
            "role_labels": ROLE_LABELS,
            "status_labels": STATUS_LABELS,
            "priority_labels": PRIORITY_LABELS,
            "statuses": STATUSES,
            "priorities": PRIORITIES,
        }

    # CLI-команды
    @app.cli.command("init-db")
    def init_db():
        """Создать таблицы и демо-данные."""
        with app.app_context():
            db.create_all()
            seed_demo_data()
            print("База данных инициализирована.")

    return app


def seed_demo_data():
    """Создать демо-пользователей и заявки."""
    if User.query.first():
        return  # Данные уже есть

    # ─── Пользователи ──────────────────────────────────────────────
    admin = User(
        username="admin",
        email="admin@kontur.local",
        full_name="Иванов Иван Иванович",
        role=UserRole.ADMIN,
        department="IT-отдел",
        position="Руководитель IT",
    )
    admin.set_password("admin123")

    agent1 = User(
        username="petrov",
        email="petrov@kontur.local",
        full_name="Петров Петр Петрович",
        role=UserRole.AGENT,
        department="IT-отдел",
        position="Специалист 1 линии",
    )
    agent1.set_password("agent123")

    agent2 = User(
        username="sidorova",
        email="sidorova@kontur.local",
        full_name="Сидорова Анна Сергеевна",
        role=UserRole.AGENT,
        department="IT-отдел",
        position="Специалист 2 линии",
    )
    agent2.set_password("agent123")

    user1 = User(
        username="ivanov_buh",
        email="ivanov.buh@kontur.local",
        full_name="Иванов Алексей Викторович",
        role=UserRole.USER,
        department="Бухгалтерия",
        position="Главный бухгалтер",
    )
    user1.set_password("user123")

    user2 = User(
        username="smirnov_hr",
        email="smirnov.hr@kontur.local",
        full_name="Смирнова Елена Михайловна",
        role=UserRole.USER,
        department="Кадры",
        position="HR-менеджер",
    )
    user2.set_password("user123")

    user3 = User(
        username="kuznetsov_wh",
        email="kuznetsov.wh@kontur.local",
        full_name="Кузнецов Дмитрий Олегович",
        role=UserRole.USER,
        department="Склад",
        position="Кладовщик",
    )
    user3.set_password("user123")

    db.session.add_all([admin, agent1, agent2, user1, user2, user3])
    db.session.flush()

    # ─── Заявки ───────────────────────────────────────────────────
    requests_data = [
        # От пользователя 1 (Бухгалтерия)
        dict(
            title="Не открывается 1С:Предприятие 8.3",
            description=(
                "При запуске 1С выдаёт ошибку 'Недостаточно памяти' и закрывается. "
                "Перезагрузка компьютера не помогла. Нужно срочно — завтра сдача отчётности."
            ),
            category="Программное обеспечение",
            priority=RequestPriority.HIGH,
            status=RequestStatus.IN_PROGRESS,
            author=user1,
            assignee=agent1,
        ),
        dict(
            title="Настроить доступ к сетевой папке бухгалтерии",
            description=(
                "Новый сотрудник (Иванов А.В.) не видит сетевую папку \\\\SRV-FS01\\buh. "
                "Права в AD выданы, но доступ нет. Прошу проверить политики группы."
            ),
            category="Доступы и права",
            priority=RequestPriority.MEDIUM,
            status=RequestStatus.NEW,
            author=user1,
            assignee=None,
        ),
        dict(
            title="Обновить Контур.Экстерн до последней версии",
            description="Требуется обновить Контур.Экстерн для корректной отправки отчётности в ФНС.",
            category="Программное обеспечение",
            priority=RequestPriority.MEDIUM,
            status=RequestStatus.RESOLVED,
            author=user1,
            assignee=agent1,
        ),

        # От пользователя 2 (Кадры)
        dict(
            title="Сломался принтер этикеток Zebra ZD420",
            description=(
                "Принтер не печатает, мигает красным индикатором. "
                "Пробовали перезагружать, менять ленту — не помогло. Нужен для печати бейджей сотрудников."
            ),
            category="Оборудование",
            priority=RequestPriority.CRITICAL,
            status=RequestStatus.IN_PROGRESS,
            author=user2,
            assignee=agent2,
        ),
        dict(
            title="Создать почтовый ящик для стажёра",
            description="Нужен корпоративный email для стажёра отдела кадров (старт в понедельник).",
            category="Почта и коммуникации",
            priority=RequestPriority.LOW,
            status=RequestStatus.CLOSED,
            author=user2,
            assignee=agent1,
        ),

        # От пользователя 3 (Склад)
        dict(
            title="Не работает сканер штрих-кодов Honeywell",
            description="Сканер не считывает коды на товарных этикетках. Пробовали на разных ПК — то же самое.",
            category="Оборудование",
            priority=RequestPriority.HIGH,
            status=RequestStatus.WAITING,
            author=user3,
            assignee=agent2,
        ),
        dict(
            title="Настроить доступ к WMS-системе",
            description="Новый кладовщику нужен доступ к WMS. Логин: kuznetsov_wh, роль: оператор склада.",
            category="Доступы и права",
            priority=RequestPriority.MEDIUM,
            status=RequestStatus.NEW,
            author=user3,
            assignee=None,
        ),
    ]

    for rd in requests_data:
        req = Request(
            title=rd["title"],
            description=rd["description"],
            category=rd["category"],
            priority=rd["priority"],
            status=rd["status"],
            author=rd["author"],
            assignee=rd["assignee"],
        )
        db.session.add(req)
        db.session.flush()

        # История статуса
        from .models import StatusHistory
        history = StatusHistory(
            request=req,
            old_status=None,
            new_status=rd["status"],
            changed_by=rd["author"],
            comment="Заявка создана",
        )
        db.session.add(history)

        # Комментарии для некоторых заявок
        if rd["title"] == "Не открывается 1С:Предприятие 8.3":
            c1 = Request.__table__.c  # noqa
            from .models import Comment
            comment = Comment(
                request=req,
                author=agent1,
                content="Проверил на удалёнке — ошибка воспроизводится. Попробую переустановить платформу 1С.",
            )
            db.session.add(comment)
            comment2 = Comment(
                request=req,
                author=user1,
                content="Хорошо, жду. Если нужно — могу прийти в офис после 14:00.",
            )
            db.session.add(comment2)

        if rd["title"] == "Сломался принтер этикеток Zebra ZD420":
            from .models import Comment
            comment = Comment(
                request=req,
                author=agent2,
                content="Заказал заменяющую головку печати. Придёт через 2 дня. Временный принтер передаю завтра утром.",
            )
            db.session.add(comment)

    db.session.commit()
    print("Демо-данные созданы.")
