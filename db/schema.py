import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "olist.sqlite")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS order_items")
    cursor.execute("DROP TABLE IF EXISTS orders")
    cursor.execute("DROP TABLE IF EXISTS products")
    cursor.execute("DROP TABLE IF EXISTS customers")

    cursor.execute("""
        CREATE TABLE customers (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            email      TEXT    NOT NULL UNIQUE,
            city       TEXT    NOT NULL,
            created_at TEXT    NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE products (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT    NOT NULL,
            category  TEXT    NOT NULL,
            price     REAL    NOT NULL CHECK(price > 0),
            stock_qty INTEGER NOT NULL CHECK(stock_qty >= 0)
        )
    """)

    cursor.execute("""
        CREATE TABLE orders (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id  INTEGER NOT NULL REFERENCES customers(id),
            created_at   TEXT    NOT NULL,
            status       TEXT    NOT NULL CHECK(status IN ('pending','shipped','delivered','cancelled')),
            total_amount REAL    NOT NULL CHECK(total_amount >= 0)
        )
    """)

    cursor.execute("""
        CREATE TABLE order_items (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id   INTEGER NOT NULL REFERENCES orders(id),
            product_id INTEGER NOT NULL REFERENCES products(id),
            quantity   INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL    NOT NULL CHECK(unit_price > 0)
        )
    """)

    conn.commit()
    conn.close()
    print(f"[schema] Tables created at: {DB_PATH}")

if __name__ == "__main__":
    create_tables()