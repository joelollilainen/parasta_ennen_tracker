import os
import secrets
from pathlib import Path

from flask import Flask

from . import auth, db, views


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH")
        or str(Path(app.instance_path) / "parasta_ennen.db"),
        # Without a configured key, sessions only last until the next restart.
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(),
        # Forms are small, and a backup of thousands of products fits in this.
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        PERMANENT_SESSION_LIFETIME=auth.LOGIN_SECONDS,
        SESSION_COOKIE_SAMESITE="Lax",
        # Send the login cookie over HTTPS only, except in local development.
        SESSION_COOKIE_SECURE=not app.debug,
    )
    app.config.update(config or {})

    db.init_app(app)
    auth.init_app(app)
    app.register_blueprint(views.bp)
    app.add_template_filter(views.finnish_date)
    app.add_template_filter(views.days_left_text)
    return app
