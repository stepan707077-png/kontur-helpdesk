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

from servicedesk.__main__ import create_app  # noqa: E402
from servicedesk.models import db, User, Request  # noqa: E402

app = create_app()
app.config["TESTING"] = True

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

    # В статичной версии формы с method="POST" понижаем до GET, чтобы GitHub Pages
    # (который отдаёт 405 на POST к статике) не ругался.
    html = re.sub(r'<form([^>]*?)method=["\']POST["\']([^>]*?)>',
                  lambda m: '<form' + m.group(1) + 'method="GET"' + m.group(2) + '>',
                  html, flags=re.I)
    # форма входа в статичной сборке ведёт на дашборд
    html = html.replace('action="login.html"', 'action="dashboard.html"')
    # фильтры на статике не ищут — отправка ведёт обратно на общий список
    html = html.replace('<form method="GET" class="filters-form" id="filtersForm">',
                        '<form method="GET" class="filters-form" id="filtersForm" action="requests.html">')
    return html


def fetch_as(user, path, query=""):
    url = path + ("?" + query if query else "")
    with app.test_client() as c:
        with c.session_transaction() as s:
            if user:
                s["user_id"] = user.id
        return c.get(url, follow_redirects=False)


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
    """Статичная страница входа: клик по демо-доступу заполняет форму и ведёт на дашборд."""
    with app.app_context():
        html = fetch_as(None, "/login").get_data(as_text=True)
    html = html.replace(
        '<form method="POST" action="/login" class="login-form" novalidate>',
        '<form method="GET" action="dashboard.html" class="login-form" novalidate>')
    html = html.replace("</body>", DEMO_JS + "</body>")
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

        # дашборды для трёх ролей
        r = fetch_as(admin, "/")
        save("index.html", r.get_data(as_text=True))
        save("dashboard.html", r.get_data(as_text=True))
        save("dashboard__agent.html", fetch_as(agent, "/").get_data(as_text=True))
        save("dashboard__user.html", fetch_as(user, "/").get_data(as_text=True))

        # страницы входа/выхода
        save("login.html", build_login_page())
        save("logout.html", placeholder_page("login.html", "Выход"))

        # заявки: списки с фильтрами, форма создания и карточки для всех ролей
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
            for req in Request.query.all():
                r = fetch_as(u, "/requests/%d" % req.id)
                if r.status_code == 200:
                    save(page_name("/requests/%d" % req.id), r.get_data(as_text=True))
                else:
                    save(page_name("/requests/%d" % req.id),
                         placeholder_page(ROLE_DASHBOARD[who], "Нет доступа"))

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
