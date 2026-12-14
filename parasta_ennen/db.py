import sqlite3
from pathlib import Path

from flask import current_app, g


def get_db():
    """Return this request's database connection, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        # SQLite ignores foreign keys unless they are enabled per connection.
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app):
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    with app.app_context(), app.open_resource("schema.sql", "r") as schema:
        get_db().executescript(schema.read())


def find_product(barcode):
    return get_db().execute(
        "SELECT id, barcode, name FROM products WHERE barcode = ?", (barcode,)
    ).fetchone()


def find_dates(barcode):
    rows = get_db().execute(
        """SELECT best_before FROM entries
           JOIN products ON products.id = entries.product_id
           WHERE barcode = ? ORDER BY best_before""",
        (barcode,),
    )
    return [row["best_before"] for row in rows]


def save_entry(barcode, name, best_before):
    """Save a date and the product's current name.

    Return False if the product already had the same date.
    """
    with get_db() as connection:  # Commits both changes, or neither.
        product_id = connection.execute(
            """INSERT INTO products (barcode, name) VALUES (?, ?)
               ON CONFLICT (barcode) DO UPDATE SET name = excluded.name
               RETURNING id""",
            (barcode, name),
        ).fetchone()["id"]
        result = connection.execute(
            """INSERT INTO entries (product_id, best_before) VALUES (?, ?)
               ON CONFLICT (product_id, best_before) DO NOTHING""",
            (product_id, best_before.isoformat()),
        )
    return result.rowcount == 1
