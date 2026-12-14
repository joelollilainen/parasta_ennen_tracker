import sqlite3
from pathlib import Path

from flask import current_app, g

from .migrations import migrate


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
    with app.app_context():
        migrate(get_db())


def find_product(barcode):
    return get_db().execute(
        "SELECT id, barcode, name FROM products WHERE barcode = ?", (barcode,)
    ).fetchone()


def find_dates(barcode):
    rows = get_db().execute(
        """SELECT best_before FROM entries
           JOIN products ON products.id = entries.product_id
           WHERE barcode = ? AND status != 'removed'
           ORDER BY best_before""",
        (barcode,),
    )
    return [row["best_before"] for row in rows]


def save_entry(barcode, name, best_before):
    """Save a date and the product's current name.

    Return False if the product already had the same date. A date that was
    removed earlier becomes active again.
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
               ON CONFLICT (product_id, best_before)
               DO UPDATE SET status = 'active' WHERE status = 'removed'""",
            (product_id, best_before.isoformat()),
        )
    return result.rowcount == 1


def list_entries():
    """Return the dates still on the shelf, earliest first."""
    return get_db().execute(
        """SELECT entries.id, name, barcode, best_before, status FROM entries
           JOIN products ON products.id = entries.product_id
           WHERE status != 'removed'
           ORDER BY best_before, name"""
    ).fetchall()


def change_status(entry_id, old_status, new_status):
    """Change a status, unless someone else has already changed it.

    Return the product's name, or None if nothing was changed.
    """
    with get_db() as connection:
        result = connection.execute(
            "UPDATE entries SET status = ? WHERE id = ? AND status = ?",
            (new_status, entry_id, old_status),
        )
        if result.rowcount == 0:
            return None
        return connection.execute(
            """SELECT name FROM products
               JOIN entries ON entries.product_id = products.id
               WHERE entries.id = ?""",
            (entry_id,),
        ).fetchone()["name"]


def get_pin(role):
    return get_db().execute(
        "SELECT hash, version FROM pins WHERE role = ?", (role,)
    ).fetchone()


def save_pin(role, pin_hash, version):
    with get_db() as connection:
        connection.execute(
            """INSERT INTO pins (role, hash, version) VALUES (?, ?, ?)
               ON CONFLICT (role)
               DO UPDATE SET hash = excluded.hash, version = excluded.version""",
            (role, pin_hash, version),
        )


def record_attempt(role, now, window_seconds, limit):
    """Record a PIN attempt and return its id, or None if the limit is reached."""
    connection = get_db()
    # The write lock keeps simultaneous attempts from being counted wrong.
    connection.execute("BEGIN IMMEDIATE")
    with connection:
        connection.execute(
            "DELETE FROM pin_attempts WHERE attempted_at <= ?", (now - window_seconds,)
        )
        count = connection.execute(
            "SELECT COUNT(*) FROM pin_attempts WHERE role = ?", (role,)
        ).fetchone()[0]
        if count >= limit:
            return None
        return connection.execute(
            "INSERT INTO pin_attempts (role, attempted_at) VALUES (?, ?)", (role, now)
        ).lastrowid


def delete_attempt(attempt_id):
    with get_db() as connection:
        connection.execute("DELETE FROM pin_attempts WHERE id = ?", (attempt_id,))


def get_discount_days():
    return get_db().execute("SELECT discount_days FROM settings").fetchone()[0]


def save_discount_days(days):
    with get_db() as connection:
        connection.execute("UPDATE settings SET discount_days = ?", (days,))


def export_products():
    """Return all products and the dates still on the shelf."""
    rows = get_db().execute(
        """SELECT barcode, name, best_before, status FROM products
           LEFT JOIN entries
               ON entries.product_id = products.id AND status != 'removed'
           ORDER BY name, barcode, best_before"""
    )
    products = {}
    for row in rows:
        product = products.setdefault(
            row["barcode"],
            {"barcode": row["barcode"], "name": row["name"], "dates": []},
        )
        if row["best_before"]:
            product["dates"].append(
                {"best_before": row["best_before"], "status": row["status"]}
            )
    return list(products.values())


def replace_products(products):
    """Replace all products and dates. PINs and settings are kept."""
    connection = get_db()
    connection.execute("BEGIN IMMEDIATE")
    with connection:  # Replaces everything, or nothing.
        # Old ids are not reused. Otherwise a button on a page opened before the
        # restore could change a different product.
        next_id = connection.execute(
            "SELECT COALESCE(MAX(id), 0) + 1 FROM entries"
        ).fetchone()[0]
        connection.execute("DELETE FROM entries")
        connection.execute("DELETE FROM products")
        for product in products:
            product_id = connection.execute(
                "INSERT INTO products (barcode, name) VALUES (?, ?)",
                (product["barcode"], product["name"]),
            ).lastrowid
            for entry in product["dates"]:
                connection.execute(
                    """INSERT INTO entries (id, product_id, best_before, status)
                       VALUES (?, ?, ?, ?)""",
                    (next_id, product_id, entry["best_before"], entry["status"]),
                )
                next_id += 1
