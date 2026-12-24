# -*- coding: utf-8 -*-
"""Запуск «Контура» на сервере: 0.0.0.0:5050, рабочая БД в instance/kontur.db."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

os.environ.setdefault("SECRET_KEY", os.environ.get("KONTUR_SECRET_KEY", "kontur-srv-2026-6f3a9c1d"))

from servicedesk.__main__ import create_app  # noqa: E402
from servicedesk.models import db  # noqa: E402
import servicedesk.__main__ as sdmain  # noqa: E402

app = create_app()

with app.app_context():
    os.makedirs(os.path.join(ROOT, "instance"), exist_ok=True)
    db.create_all()
    sdmain.seed_demo_data()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True, use_reloader=False)
