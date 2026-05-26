import random
from datetime import datetime, timedelta
from faker import Faker
from db.schema import get_connection, create_tables

fake = Faker("en_IN")
random.seed(42)
Faker.seed(42)

CITIES = [
    "Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow",
    "Surat", "Kanpur", "Nagpur", "Indore", "Bhopal",
]

PRODUCTS = [
    ("Wireless Earbuds Pro",      "Electronics", 1299.0,  45),
    ("USB-C Hub 7-in-1",          "Electronics",  899.0,  80),
    ("Mechanical Keyboard",       "Electronics", 3499.0,  30),
    ("Webcam 1080p",              "Electronics", 1999.0,  55),
    ("Phone Stand Adjustable",    "Electronics",  299.0, 120),
    ("Noise Cancel Headphones",   "Electronics", 5999.0,  20),
    ("Smart LED Strip 5m",        "Electronics",  699.0,  60),
    ("Portable Charger 20000mAh", "Electronics", 1499.0,  40),
    ("Running Shoes Men",         "Footwear",    2499.0,  35),
    ("Casual Sneakers Women",     "Footwear",    1899.0,  50),
    ("Formal Leather Shoes",      "Footwear",    3299.0,  25),
    ("Sports Sandals",            "Footwear",     899.0,  70),
    ("Cotton T-Shirt Pack 3",     "Clothing",     599.0, 150),
    ("Denim Jeans Slim Fit",      "Clothing",    1299.0,  60),
    ("Hoodie Unisex",             "Clothing",    1099.0,  45),
    ("Formal Shirt Men",          "Clothing",     849.0,  80),
    ("Kurti Set Women",           "Clothing",    1199.0,  55),
    ("Stainless Steel Bottle",    "Kitchen",      399.0, 200),
    ("Non-Stick Pan 28cm",        "Kitchen",      999.0,  40),
    ("Electric Kettle 1.5L",      "Kitchen",      799.0,  60),
    ("Air Fryer 4L",              "Kitchen",     3999.0,  15),
    ("Coffee Mug Set 6pcs",       "Kitchen",      499.0,  90),
    ("Yoga Mat 6mm",              "Sports",       699.0,  75),
    ("Resistance Bands Set",      "Sports",       449.0, 100),
    ("Dumbbells 5kg Pair",        "Sports",      1299.0,  30),
    ("Skipping Rope",             "Sports",       249.0, 120),
]

STATUSES = ["pending", "shipped", "delivered", "cancelled"]
STATUS_WEIGHTS = [0.15, 0.20, 0.55, 0.10]

def random_date(days_back=180):
    delta = timedelta(days=random.randint(0, days_back))
    return (datetime.now() - delta).strftime("%Y-%m-%d")

def seed_customers(conn, n=80):
    emails_used = set()
    rows = []
    while len(rows) < n:
        email = fake.email()
        if email in emails_used:
            continue
        emails_used.add(email)
        rows.append((fake.name(), email, random.choice(CITIES), random_date(365)))
    conn.executemany(
        "INSERT INTO customers (name, email, city, created_at) VALUES (?,?,?,?)", rows
    )
    ids = [r[0] for r in conn.execute("SELECT id FROM customers").fetchall()]
    print(f"[seed] {len(ids)} customers inserted")
    return ids

def seed_products(conn):
    conn.executemany(
        "INSERT INTO products (name, category, price, stock_qty) VALUES (?,?,?,?)", PRODUCTS
    )
    ids = [r[0] for r in conn.execute("SELECT id FROM products").fetchall()]
    print(f"[seed] {len(ids)} products inserted")
    return ids

def seed_orders_and_items(conn, customer_ids, product_ids, n_orders=200):
    for _ in range(n_orders):
        customer_id = random.choice(customer_ids)
        status      = random.choices(STATUSES, STATUS_WEIGHTS)[0]
        created_at  = random_date(180)
        chosen_pids = random.sample(product_ids, min(random.randint(1, 4), len(product_ids)))
        placeholders = ",".join("?" * len(chosen_pids))
        prices = {
            r[0]: r[1] for r in conn.execute(
                f"SELECT id, price FROM products WHERE id IN ({placeholders})", chosen_pids
            ).fetchall()
        }
        items = []
        total = 0.0
        for pid in chosen_pids:
            qty = random.randint(1, 3)
            unit_price = prices[pid]
            total += qty * unit_price
            items.append((pid, qty, unit_price))
        cursor = conn.execute(
            "INSERT INTO orders (customer_id, created_at, status, total_amount) VALUES (?,?,?,?)",
            (customer_id, created_at, status, round(total, 2)),
        )
        order_id = cursor.lastrowid
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?,?,?,?)",
            [(order_id, pid, qty, up) for pid, qty, up in items],
        )
    print(f"[seed] {conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]} orders inserted")

def run_seed():
    print("[seed] Recreating schema...")
    create_tables()
    conn = get_connection()
    try:
        customer_ids = seed_customers(conn)
        product_ids  = seed_products(conn)
        seed_orders_and_items(conn, customer_ids, product_ids)
        conn.commit()
        print("[seed] ✓ Database seeded successfully!")
    except Exception as exc:
        conn.rollback()
        print(f"[seed] ERROR: {exc}")
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    run_seed()