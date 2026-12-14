CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    barcode TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
);

-- best_before is an ISO date (YYYY-MM-DD), so text order is also date order.
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products (id),
    best_before TEXT NOT NULL,
    UNIQUE (product_id, best_before)
);
