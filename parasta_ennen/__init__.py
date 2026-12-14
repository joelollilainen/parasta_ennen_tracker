import os
import secrets
from pathlib import Path

from flask import Flask

from . import db, views


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=str(Path(app.instance_path) / "parasta_ennen.db"),
        # Without a configured key, sessions only last until the next restart.
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(),
        # Products are discounted this many days before their best-before date.
        DISCOUNT_DAYS=14,
    )
    app.config.update(config or {})

    db.init_app(app)
    app.register_blueprint(views.bp)
    app.add_template_filter(views.finnish_date)
    app.add_template_filter(views.days_left_text)
    return app
