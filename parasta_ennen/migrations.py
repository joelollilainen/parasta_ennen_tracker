"""Database changes in the order they are applied.

Never edit a migration that has been released. Add a new one to the end.
"""

MIGRATIONS = [
    # 1: products and their dates. best_before is an ISO date (YYYY-MM-DD), so
    # text order is also date order. IF NOT EXISTS covers databases created
    # before migrations were introduced.
    [
        """CREATE TABLE IF NOT EXISTS products (
               id INTEGER PRIMARY KEY,
               barcode TEXT NOT NULL UNIQUE,
               name TEXT NOT NULL
           )""",
        """CREATE TABLE IF NOT EXISTS entries (
               id INTEGER PRIMARY KEY,
               product_id INTEGER NOT NULL REFERENCES products (id),
               best_before TEXT NOT NULL,
               UNIQUE (product_id, best_before)
           )""",
    ],
    # 2: what has been done to the products with this date.
    [
        """ALTER TABLE entries ADD COLUMN status TEXT NOT NULL DEFAULT 'active'
           CHECK (status IN ('active', 'discounted', 'removed'))""",
    ],
]


def migrate(connection):
    """Apply the migrations this database does not have yet."""
    # Taking the write lock first stops two server processes migrating at once.
    connection.execute("BEGIN IMMEDIATE")
    with connection:  # Commits everything, or nothing if a step fails.
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        for statements in MIGRATIONS[version:]:
            for statement in statements:
                connection.execute(statement)
        connection.execute(f"PRAGMA user_version = {max(version, len(MIGRATIONS))}")
