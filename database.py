"""VoiceLedger – database layer (SQLite, no server needed).

MULTI-SHOP DESIGN
  owners (login accounts)  1 ──── * shops (each with its own unique Shop ID, e.g. VL-7K3QXA)
  shops  1 ──── * products | customers | sales | expenses       (every row carries shop_id)
  sales  1 ──── * sale_items        customers 1 ──── * credit_txns
Every shop-level function takes `shop_id` as its FIRST argument and filters on it, so data
from different shops can never be mixed. Owner-level functions check that the shop belongs
to the logged-in owner before any change is made.
"""
import difflib
import hashlib
import hmac
import os
import random
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo("Asia/Kolkata")
except Exception:
    _TZ = None

DB_PATH = os.environ.get(
    "DUKAAN_MITRA_DB",
    os.environ.get(
        "VOICELEDGER_DB",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "voiceledger.db"),
    ),
)

EXPENSE_CATEGORIES = ["Supplies", "Rent", "Utilities", "Transport", "Salary", "Food", "Other"]
PRODUCT_CATEGORIES = ["Grocery", "Dairy", "Snacks", "Beverages", "Household", "Personal Care", "Other"]
UNITS = ["kg", "packet", "litre", "piece", "dozen", "bottle"]
SHOP_TYPES = ["Small Shop", "Supermarket"]


# --------------------------------------------------------------------------- helpers
def now():
    return datetime.now(_TZ).replace(tzinfo=None) if _TZ else datetime.now()


def now_str():
    return now().strftime("%Y-%m-%d %H:%M:%S")


def today_str():
    return now().strftime("%Y-%m-%d")


@contextmanager
def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query(sql, params=()):
    with get_conn() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


def query_one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    with get_conn() as c:
        return c.execute(sql, params).lastrowid


# --------------------------------------------------------------------------- schema
SCHEMA = """
CREATE TABLE IF NOT EXISTS owners(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shops(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_code TEXT NOT NULL UNIQUE,
    owner_id INTEGER NOT NULL REFERENCES owners(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    contact TEXT NOT NULL,
    shop_type TEXT NOT NULL CHECK(shop_type IN ('Small Shop','Supermarket')),
    open_time TEXT NOT NULL DEFAULT '08:00',
    close_time TEXT NOT NULL DEFAULT '21:00',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_shops_owner ON shops(owner_id);
CREATE TABLE IF NOT EXISTS products(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name TEXT NOT NULL COLLATE NOCASE,
    category TEXT NOT NULL DEFAULT 'Other',
    price REAL NOT NULL CHECK(price >= 0),
    stock REAL NOT NULL DEFAULT 0 CHECK(stock >= 0),
    min_stock REAL NOT NULL DEFAULT 5,
    unit TEXT NOT NULL DEFAULT 'piece',
    location TEXT NOT NULL DEFAULT '',
    UNIQUE(shop_id, name)
);
CREATE TABLE IF NOT EXISTS customers(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name TEXT NOT NULL COLLATE NOCASE,
    phone TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(shop_id, name)
);
CREATE TABLE IF NOT EXISTS sales(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
    payment_type TEXT NOT NULL DEFAULT 'cash',
    total REAL NOT NULL,
    note TEXT
);
CREATE TABLE IF NOT EXISTS sale_items(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id INTEGER,
    product_name TEXT NOT NULL,
    qty REAL NOT NULL,
    price REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS expenses(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL CHECK(amount > 0),
    description TEXT
);
CREATE TABLE IF NOT EXISTS credit_txns(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK(kind IN ('credit','payment')),
    amount REAL NOT NULL CHECK(amount > 0),
    note TEXT,
    sale_id INTEGER REFERENCES sales(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS shopping_list(
    session_id TEXT NOT NULL,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    qty REAL NOT NULL,
    PRIMARY KEY(session_id, product_id)
);
CREATE INDEX IF NOT EXISTS idx_products_shop ON products(shop_id);
CREATE INDEX IF NOT EXISTS idx_sales_shop ON sales(shop_id, created_at);
CREATE INDEX IF NOT EXISTS idx_expenses_shop ON expenses(shop_id, created_at);
CREATE INDEX IF NOT EXISTS idx_customers_shop ON customers(shop_id);
"""

# (name, category, price, stock, min_stock, unit, location)
SAMPLE_SMALL = [
    ("Rice", "Grocery", 60, 45, 10, "kg", "Shelf A1"), ("Sugar", "Grocery", 45, 30, 10, "kg", "Shelf A1"),
    ("Atta", "Grocery", 48, 25, 8, "kg", "Shelf A2"), ("Toor Dal", "Grocery", 140, 18, 6, "kg", "Shelf A2"),
    ("Cooking Oil", "Grocery", 150, 12, 5, "litre", "Shelf B1"), ("Salt", "Grocery", 22, 40, 10, "packet", "Shelf B1"),
    ("Milk", "Dairy", 28, 4, 10, "packet", "Fridge near counter"), ("Eggs", "Dairy", 7, 60, 24, "piece", "Counter tray"),
    ("Biscuits", "Snacks", 10, 50, 15, "packet", "Front rack"), ("Maggi Noodles", "Snacks", 14, 35, 12, "packet", "Front rack"),
    ("Tea Powder", "Beverages", 120, 3, 5, "packet", "Shelf B2"), ("Soap", "Personal Care", 38, 22, 8, "piece", "Shelf C1"),
]
SAMPLE_SUPER = [
    ("Rice", "Grocery", 56, 220, 40, "kg", "Aisle 1 · Rack A"), ("Sugar", "Grocery", 43, 150, 30, "kg", "Aisle 1 · Rack A"),
    ("Atta", "Grocery", 45, 180, 40, "kg", "Aisle 1 · Rack B"), ("Toor Dal", "Grocery", 132, 90, 20, "kg", "Aisle 2 · Rack A"),
    ("Cooking Oil", "Grocery", 142, 70, 20, "litre", "Aisle 2 · Rack C"), ("Milk", "Dairy", 27, 120, 40, "packet", "Chiller 1"),
    ("Eggs", "Dairy", 6.5, 300, 90, "piece", "Chiller 2"), ("Biscuits", "Snacks", 10, 200, 50, "packet", "Aisle 4 · Rack B"),
    ("Chips", "Snacks", 20, 150, 40, "packet", "Aisle 4 · Rack A"), ("Tea Powder", "Beverages", 112, 60, 20, "packet", "Aisle 3 · Rack C"),
    ("Cold Drink", "Beverages", 40, 8, 30, "bottle", "Aisle 3 · Cooler"), ("Soap", "Personal Care", 35, 100, 30, "piece", "Aisle 6 · Rack A"),
    ("Shampoo", "Personal Care", 110, 45, 15, "bottle", "Aisle 6 · Rack B"), ("Detergent", "Household", 95, 55, 15, "packet", "Aisle 7 · Rack A"),
    ("Toothpaste", "Personal Care", 85, 60, 20, "piece", "Aisle 6 · Rack C"), ("Bread", "Snacks", 35, 6, 20, "packet", "Bakery counter"),
]


# --------------------------------------------------------------------------- start-up / migration
def _is_legacy():
    """True when an old single-shop database (no shop_id column) is found."""
    if not os.path.exists(DB_PATH):
        return False
    with get_conn() as c:
        cols = [r["name"] for r in c.execute("PRAGMA table_info(products)").fetchall()]
    return bool(cols) and "shop_id" not in cols


def init_db():
    legacy = None
    if _is_legacy():  # upgrade a database made by the single-shop version
        tables = ["products", "customers", "sales", "sale_items", "expenses", "credit_txns"]
        with get_conn() as c:
            legacy = {t: [dict(r) for r in c.execute(f"SELECT * FROM {t}").fetchall()] for t in tables}
        os.replace(DB_PATH, DB_PATH + ".bak_single_shop")  # safe backup of the old file
    with get_conn() as c:
        c.executescript(SCHEMA)
    if legacy is not None:
        _import_legacy(legacy)
    elif not query_one("SELECT id FROM owners LIMIT 1"):
        seed_demo_account()


def _import_legacy(data):
    owner = create_owner("demo", "Demo Shopkeeper", "demo123")
    shop = create_shop(owner, "My Shop", "Address not set yet", "Not set", "Small Shop", "08:00", "21:00")
    with get_conn() as c:
        for t in ["products", "customers", "sales", "sale_items", "expenses", "credit_txns"]:
            for row in data[t]:
                if t in ("products", "customers", "sales", "expenses"):
                    row["shop_id"] = shop
                cols = ",".join(row)
                c.execute(f"INSERT INTO {t}({cols}) VALUES({','.join('?' * len(row))})", list(row.values()))


def seed_demo_account():
    owner = create_owner("demo", "Demo Shopkeeper", "demo123")
    create_shop(owner, "Sri Lakshmi Kirana Store", "12 Market Road, Demo Nagar", "9876500001", "Small Shop",
                "07:00", "21:30", sample=True)
    create_shop(owner, "FreshMart Supermarket", "45 Ring Road, Demo Nagar", "9876500002", "Supermarket",
                "09:00", "22:00", sample=True)


def seed_shop(shop_id, shop_type):
    """Fill ONE shop with sample products, customers, sales, expenses and udhaar."""
    rng = random.Random(shop_id * 7)
    products = SAMPLE_SUPER if shop_type == "Supermarket" else SAMPLE_SMALL
    people = ["Priya", "Kiran", "Mohan"] if shop_type == "Supermarket" else ["Ravi", "Lakshmi", "Suresh", "Anita"]
    with get_conn() as c:
        for p in products:
            c.execute("INSERT INTO products(shop_id,name,category,price,stock,min_stock,unit,location) VALUES(?,?,?,?,?,?,?,?)",
                      (shop_id, *p))
        for n in people:
            c.execute("INSERT INTO customers(shop_id,name,phone,created_at) VALUES(?,?,?,?)", (shop_id, n, "", now_str()))
        prods = [dict(r) for r in c.execute("SELECT * FROM products WHERE shop_id=?", (shop_id,)).fetchall()]
        base = now()
        for d in range(13, -1, -1):
            day = base - timedelta(days=d)
            for _ in range(rng.randint(3, 6) if d else 3):
                lines = [(i, float(rng.randint(1, 3)), i["price"]) for i in rng.sample(prods, rng.randint(1, 3))]
                total = sum(q * p for _, q, p in lines)
                ts = day.replace(hour=rng.randint(8, 11) if d == 0 else rng.randint(8, 20), minute=rng.randint(0, 59),
                                 second=0).strftime("%Y-%m-%d %H:%M:%S")
                sid = c.execute("INSERT INTO sales(shop_id,created_at,payment_type,total,note) VALUES(?,?,?,?,?)",
                                (shop_id, ts, "cash", total, "Sample sale")).lastrowid
                for i, q, p in lines:
                    c.execute("INSERT INTO sale_items(sale_id,product_id,product_name,qty,price) VALUES(?,?,?,?,?)",
                              (sid, i["id"], i["name"], q, p))
            for _ in range(rng.randint(1, 2)):
                cat = rng.choice(EXPENSE_CATEGORIES)
                ts = day.replace(hour=rng.randint(9, 19), minute=rng.randint(0, 59), second=0).strftime("%Y-%m-%d %H:%M:%S")
                c.execute("INSERT INTO expenses(shop_id,created_at,category,amount,description) VALUES(?,?,?,?,?)",
                          (shop_id, ts, cat, rng.choice([80, 120, 150, 200, 250, 400, 600]), f"Sample {cat.lower()} expense"))
        ids = {r["name"]: r["id"] for r in c.execute("SELECT id,name FROM customers WHERE shop_id=?", (shop_id,)).fetchall()}
        plan = [(people[0], "credit", 300, 4, "Groceries on credit"), (people[0], "payment", 100, 2, "Part payment"),
                (people[1], "credit", 450, 6, "Monthly groceries"), (people[2], "credit", 120, 1, "Milk and biscuits")]
        for who, kind, amt, ago, note in plan:
            c.execute("INSERT INTO credit_txns(created_at,customer_id,kind,amount,note) VALUES(?,?,?,?,?)",
                      ((base - timedelta(days=ago)).strftime("%Y-%m-%d %H:%M:%S"), ids[who], kind, amt, note))


def reset_shop_data(shop_id):
    """Erase ONE shop's records and restore sample data for it. Other shops are untouched."""
    shop = get_shop(shop_id)
    with get_conn() as c:
        c.execute("DELETE FROM shopping_list WHERE product_id IN (SELECT id FROM products WHERE shop_id=?)", (shop_id,))
        c.execute("DELETE FROM credit_txns WHERE customer_id IN (SELECT id FROM customers WHERE shop_id=?)", (shop_id,))
        for t in ["sales", "expenses", "customers", "products"]:
            c.execute(f"DELETE FROM {t} WHERE shop_id=?", (shop_id,))
    seed_shop(shop_id, shop["shop_type"])


# --------------------------------------------------------------------------- owners (login accounts)
def _hash(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120_000).hex()


def create_owner(username, full_name, password):
    username = username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", username):
        raise ValueError("Username must be 3–30 characters: letters, numbers, dot, dash or underscore.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    salt = secrets.token_hex(16)
    try:
        return execute("INSERT INTO owners(username,full_name,password_hash,salt,created_at) VALUES(?,?,?,?,?)",
                       (username, full_name.strip() or username, _hash(password, salt), salt, now_str()))
    except sqlite3.IntegrityError:
        raise ValueError("That username is already taken.")


def authenticate(username, password):
    row = query_one("SELECT * FROM owners WHERE username=?", (username.strip(),))
    if row and hmac.compare_digest(row["password_hash"], _hash(password, row["salt"])):
        return {"id": row["id"], "username": row["username"], "full_name": row["full_name"]}
    return None


# --------------------------------------------------------------------------- shops
def _valid_time(t):
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t or ""):
        raise ValueError("Opening/closing time must look like 08:30.")


def _check_shop_fields(name, address, contact, shop_type, open_time, close_time):
    if not name.strip() or not address.strip() or not contact.strip():
        raise ValueError("Shop name, address and contact details are all required.")
    if shop_type not in SHOP_TYPES:
        raise ValueError("Choose a shop type: Small Shop or Supermarket.")
    _valid_time(open_time)
    _valid_time(close_time)


def create_shop(owner_id, name, address, contact, shop_type, open_time, close_time, sample=False):
    """Register a new shop for an owner. Returns the internal shop id. A unique Shop ID (shop_code) is generated."""
    _check_shop_fields(name, address, contact, shop_type, open_time, close_time)
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    with get_conn() as c:
        while True:
            code = "VL-" + "".join(secrets.choice(alphabet) for _ in range(6))
            if not c.execute("SELECT 1 FROM shops WHERE shop_code=?", (code,)).fetchone():
                break
        sid = c.execute("""INSERT INTO shops(shop_code,owner_id,name,address,contact,shop_type,open_time,close_time,created_at)
                           VALUES(?,?,?,?,?,?,?,?,?)""",
                        (code, owner_id, name.strip(), address.strip(), contact.strip(), shop_type, open_time, close_time,
                         now_str())).lastrowid
    if sample:
        seed_shop(sid, shop_type)
    return sid


def update_shop(owner_id, shop_id, name, address, contact, shop_type, open_time, close_time):
    _check_shop_fields(name, address, contact, shop_type, open_time, close_time)
    with get_conn() as c:
        cur = c.execute("""UPDATE shops SET name=?,address=?,contact=?,shop_type=?,open_time=?,close_time=?
                           WHERE id=? AND owner_id=?""",
                        (name.strip(), address.strip(), contact.strip(), shop_type, open_time, close_time, shop_id, owner_id))
        if cur.rowcount == 0:
            raise PermissionError("You can only edit shops that belong to your account.")


def owner_shops(owner_id):
    return query("SELECT * FROM shops WHERE owner_id=? ORDER BY name", (owner_id,))


def owner_owns_shop(owner_id, shop_id):
    return query_one("SELECT 1 AS ok FROM shops WHERE id=? AND owner_id=?", (shop_id, owner_id)) is not None


def get_shop(shop_id):
    return query_one("SELECT * FROM shops WHERE id=?", (shop_id,))


def get_shop_by_code(code):
    return query_one("SELECT * FROM shops WHERE shop_code=?", (code.strip().upper(),))


def search_shops(text="", limit=30):
    """Customer-facing search by shop name, address/location or Shop ID. Returns public fields only."""
    rows = query("SELECT id, shop_code, name, address, contact, shop_type, open_time, close_time FROM shops ORDER BY name")
    toks = text.lower().split()
    if toks:
        rows = [r for r in rows if all(t in f"{r['name']} {r['address']} {r['shop_code']}".lower() for t in toks)]
    return rows[:limit]


def fmt_time(hhmm):
    try:
        h, m = (int(x) for x in hhmm.split(":"))
        return datetime(2000, 1, 1, h, m).strftime("%I:%M %p").lstrip("0")
    except Exception:
        return hhmm


def hours_text(shop):
    return f"{fmt_time(shop['open_time'])} – {fmt_time(shop['close_time'])}"


def is_open_now(shop):
    n, o, c = now().strftime("%H:%M"), shop["open_time"], shop["close_time"]
    return (o <= n < c) if o < c else (n >= o or n < c)


# --------------------------------------------------------------------------- products  (all take shop_id first)
def list_products(shop_id, search=""):
    sql, params = "SELECT * FROM products WHERE shop_id=?", [shop_id]
    if search.strip():
        sql += " AND (name LIKE ? OR category LIKE ? OR location LIKE ?)"
        params += [f"%{search.strip()}%"] * 3
    return query(sql + " ORDER BY name", params)


def get_product(shop_id, pid):
    return query_one("SELECT * FROM products WHERE id=? AND shop_id=?", (pid, shop_id))


def add_product(shop_id, name, category, price, stock, min_stock, unit, location=""):
    name = name.strip()
    if not name:
        raise ValueError("Product name is required.")
    try:
        return execute("INSERT INTO products(shop_id,name,category,price,stock,min_stock,unit,location) VALUES(?,?,?,?,?,?,?,?)",
                       (shop_id, name, category, float(price), float(stock), float(min_stock), unit, location.strip()))
    except sqlite3.IntegrityError:
        raise ValueError(f"This shop already has a product named '{name}'.")


def update_product(shop_id, pid, name, category, price, stock, min_stock, unit, location=""):
    name = name.strip()
    if not name:
        raise ValueError("Product name is required.")
    try:
        execute("UPDATE products SET name=?,category=?,price=?,stock=?,min_stock=?,unit=?,location=? WHERE id=? AND shop_id=?",
                (name, category, float(price), float(stock), float(min_stock), unit, location.strip(), pid, shop_id))
    except sqlite3.IntegrityError:
        raise ValueError(f"This shop already has another product named '{name}'.")


def delete_product(shop_id, pid):
    execute("DELETE FROM products WHERE id=? AND shop_id=?", (pid, shop_id))


def adjust_stock(shop_id, pid, delta):
    execute("UPDATE products SET stock=MAX(stock+?,0) WHERE id=? AND shop_id=?", (float(delta), pid, shop_id))
    return get_product(shop_id, pid)["stock"]


def set_stock(shop_id, pid, qty):
    execute("UPDATE products SET stock=? WHERE id=? AND shop_id=?", (max(float(qty), 0), pid, shop_id))


def low_stock(shop_id):
    return query("SELECT * FROM products WHERE shop_id=? AND stock <= min_stock ORDER BY stock", (shop_id,))


def _norm(s):
    toks = []
    for t in re.findall(r"[a-z0-9]+", s.lower()):
        if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        toks.append(t)
    return " ".join(toks)


_STOP = {"the", "a", "an", "of", "my", "me", "to", "in", "is", "are", "do", "you", "have", "any", "some",
         "please", "for", "and", "list", "shopping", "stock", "price", "how", "much", "many", "packet",
         "kg", "litre", "liter", "need", "want", "add", "remove", "from", "left", "available", "it",
         "what", "show", "cost", "sold", "sell", "rupee", "today", "total", "piece", "unit", "dozen",
         "paid", "spent", "expense", "owes", "took", "credit", "change", "set", "make", "buy", "get",
         "where", "open", "shop", "time", "hours", "close", "address", "contact", "aisle", "shelf", "location"}


def find_product_in_text(shop_id, text):
    """Find the product (of THIS shop) mentioned in a sentence: exact name, word match, then fuzzy."""
    prods = query("SELECT * FROM products WHERE shop_id=?", (shop_id,))
    nt = " " + _norm(text) + " "
    best = None
    for pr in prods:
        n = _norm(pr["name"])
        if f" {n} " in nt and (best is None or len(n) > len(_norm(best["name"]))):
            best = pr
    if best:
        return best
    toks = {t for t in nt.split() if t not in _STOP and len(t) > 2 and not t.isdigit()}
    for pr in prods:
        if toks & {w for w in _norm(pr["name"]).split() if w not in _STOP}:
            return pr
    for t in toks:
        for pr in prods:
            for w in _norm(pr["name"]).split():
                if w not in _STOP and difflib.SequenceMatcher(None, t, w).ratio() >= 0.84:
                    return pr
    return None


# --------------------------------------------------------------------------- sales
def record_sale(shop_id, items, customer_id=None, payment_type="cash", note="", created_at=None):
    """items = [{'product_id': int|None, 'name': str, 'qty': float, 'price': float}]"""
    items = [i for i in items if float(i["qty"]) > 0]
    if not items:
        raise ValueError("Add at least one item to the sale.")
    if payment_type == "credit" and not customer_id:
        raise ValueError("Choose a customer for an udhaar (credit) sale.")
    total = round(sum(float(i["qty"]) * float(i["price"]) for i in items), 2)
    ts = created_at or now_str()
    with get_conn() as c:
        if customer_id and not c.execute("SELECT 1 FROM customers WHERE id=? AND shop_id=?", (customer_id, shop_id)).fetchone():
            raise ValueError("That customer does not belong to this shop.")
        for i in items:
            if i.get("product_id") and not c.execute("SELECT 1 FROM products WHERE id=? AND shop_id=?",
                                                     (i["product_id"], shop_id)).fetchone():
                raise ValueError(f"'{i['name']}' does not belong to this shop.")
        sid = c.execute("INSERT INTO sales(shop_id,created_at,customer_id,payment_type,total,note) VALUES(?,?,?,?,?,?)",
                        (shop_id, ts, customer_id, payment_type, total, note)).lastrowid
        for i in items:
            qty, price, pid = float(i["qty"]), float(i["price"]), i.get("product_id")
            c.execute("INSERT INTO sale_items(sale_id,product_id,product_name,qty,price) VALUES(?,?,?,?,?)",
                      (sid, pid, i["name"], qty, price))
            if pid:
                c.execute("UPDATE products SET stock=MAX(stock-?,0) WHERE id=? AND shop_id=?", (qty, pid, shop_id))
        if payment_type == "credit":
            c.execute("INSERT INTO credit_txns(created_at,customer_id,kind,amount,note,sale_id) VALUES(?,?,'credit',?,?,?)",
                      (ts, customer_id, total, f"Sale #{sid}", sid))
    return sid


def delete_sale(shop_id, sale_id):
    """Delete a sale of this shop, put its stock back and remove its linked credit entry."""
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM sales WHERE id=? AND shop_id=?", (sale_id, shop_id)).fetchone():
            raise ValueError("That sale does not belong to this shop.")
        for r in c.execute("SELECT product_id,qty FROM sale_items WHERE sale_id=?", (sale_id,)).fetchall():
            if r["product_id"]:
                c.execute("UPDATE products SET stock=stock+? WHERE id=? AND shop_id=?", (r["qty"], r["product_id"], shop_id))
        c.execute("DELETE FROM sales WHERE id=? AND shop_id=?", (sale_id, shop_id))


def list_sales(shop_id, start, end, payment=None, search=""):
    sql = """SELECT s.id, s.created_at, COALESCE(c.name,'Walk-in') AS customer, s.payment_type, s.total,
                    COALESCE(s.note,'') AS note,
                    (SELECT GROUP_CONCAT(product_name || ' x' || printf('%g', qty), ', ')
                       FROM sale_items WHERE sale_id=s.id) AS items
             FROM sales s LEFT JOIN customers c ON c.id=s.customer_id
             WHERE s.shop_id=? AND date(s.created_at) BETWEEN ? AND ?"""
    params = [shop_id, start, end]
    if payment:
        sql += " AND s.payment_type=?"
        params.append(payment)
    rows = query(sql + " ORDER BY s.created_at DESC, s.id DESC", params)
    q = search.strip().lower()
    if q:
        rows = [r for r in rows if q in (r["items"] or "").lower() or q in r["customer"].lower()
                or q in r["note"].lower() or q == str(r["id"])]
    return rows


def sales_summary(shop_id, start, end):
    r = query_one("SELECT COALESCE(SUM(total),0) AS t, COUNT(*) AS n FROM sales "
                  "WHERE shop_id=? AND date(created_at) BETWEEN ? AND ?", (shop_id, start, end))
    return r["t"], r["n"]


def top_products(shop_id, start, end, limit=8):
    return query("""SELECT product_name AS name, ROUND(SUM(qty),2) AS qty, ROUND(SUM(qty*price),2) AS revenue
                    FROM sale_items si JOIN sales s ON s.id=si.sale_id
                    WHERE s.shop_id=? AND date(s.created_at) BETWEEN ? AND ?
                    GROUP BY product_name ORDER BY qty DESC LIMIT ?""", (shop_id, start, end, limit))


def _daily(shop_id, table, col, days):
    start = (now() - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    rows = query(f"SELECT date(created_at) AS d, SUM({col}) AS t FROM {table} "
                 f"WHERE shop_id=? AND date(created_at)>=? GROUP BY d", (shop_id, start))
    got = {r["d"]: r["t"] for r in rows}
    out = []
    for i in range(days - 1, -1, -1):
        d = now() - timedelta(days=i)
        out.append({"Day": d.strftime("%a %d"), "Amount": float(got.get(d.strftime("%Y-%m-%d"), 0))})
    return out


def daily_sales(shop_id, days=7):
    return _daily(shop_id, "sales", "total", days)


def daily_expenses(shop_id, days=7):
    return _daily(shop_id, "expenses", "amount", days)


# --------------------------------------------------------------------------- expenses
def add_expense(shop_id, category, amount, description="", created_at=None):
    if float(amount) <= 0:
        raise ValueError("Amount must be more than zero.")
    return execute("INSERT INTO expenses(shop_id,created_at,category,amount,description) VALUES(?,?,?,?,?)",
                   (shop_id, created_at or now_str(), category, float(amount), description.strip()))


def delete_expense(shop_id, eid):
    execute("DELETE FROM expenses WHERE id=? AND shop_id=?", (eid, shop_id))


def list_expenses(shop_id, start, end, categories=None, search=""):
    rows = query("SELECT * FROM expenses WHERE shop_id=? AND date(created_at) BETWEEN ? AND ? "
                 "ORDER BY created_at DESC, id DESC", (shop_id, start, end))
    if categories:
        rows = [r for r in rows if r["category"] in categories]
    q = search.strip().lower()
    if q:
        rows = [r for r in rows if q in (r["description"] or "").lower() or q in r["category"].lower()]
    return rows


def expense_total(shop_id, start, end):
    return query_one("SELECT COALESCE(SUM(amount),0) AS t FROM expenses WHERE shop_id=? AND date(created_at) BETWEEN ? AND ?",
                     (shop_id, start, end))["t"]


def expense_by_category(shop_id, start, end):
    return query("""SELECT category AS Category, SUM(amount) AS Amount FROM expenses
                    WHERE shop_id=? AND date(created_at) BETWEEN ? AND ? GROUP BY category ORDER BY Amount DESC""",
                 (shop_id, start, end))


# --------------------------------------------------------------------------- customers & credit
def add_customer(shop_id, name, phone=""):
    name = name.strip()
    if not name:
        raise ValueError("Customer name is required.")
    try:
        return execute("INSERT INTO customers(shop_id,name,phone,created_at) VALUES(?,?,?,?)",
                       (shop_id, name, phone.strip(), now_str()))
    except sqlite3.IntegrityError:
        raise ValueError(f"Customer '{name}' already exists in this shop.")


def list_customers(shop_id, search=""):
    rows = query("""SELECT c.id, c.name, COALESCE(c.phone,'') AS phone,
                    COALESCE((SELECT SUM(CASE WHEN kind='credit' THEN amount ELSE -amount END)
                              FROM credit_txns WHERE customer_id=c.id),0) AS balance
                    FROM customers c WHERE c.shop_id=? ORDER BY c.name""", (shop_id,))
    q = search.strip().lower()
    return [r for r in rows if q in r["name"].lower()] if q else rows


def get_customer(shop_id, cid):
    return next((c for c in list_customers(shop_id) if c["id"] == cid), None)


def find_customer_in_text(shop_id, text):
    low = text.lower()
    for c in sorted(list_customers(shop_id), key=lambda x: -len(x["name"])):
        if re.search(rf"(?<!\w){re.escape(c['name'].lower())}(?!\w)", low):
            return c
    return None


def find_or_create_customer(shop_id, name):
    """Returns (customer_dict, created_bool)."""
    name = name.strip()
    row = query_one("SELECT id FROM customers WHERE shop_id=? AND name=?", (shop_id, name))
    if row:
        return get_customer(shop_id, row["id"]), False
    return get_customer(shop_id, add_customer(shop_id, name)), True


def add_credit(shop_id, cid, amount, note="Credit given"):
    if float(amount) <= 0:
        raise ValueError("Amount must be more than zero.")
    if not get_customer(shop_id, cid):
        raise ValueError("That customer does not belong to this shop.")
    return execute("INSERT INTO credit_txns(created_at,customer_id,kind,amount,note) VALUES(?,?,'credit',?,?)",
                   (now_str(), cid, float(amount), note))


def add_payment(shop_id, cid, amount, note="Payment received"):
    amount = float(amount)
    if amount <= 0:
        raise ValueError("Amount must be more than zero.")
    cust = get_customer(shop_id, cid)
    if not cust:
        raise ValueError("That customer does not belong to this shop.")
    if amount > cust["balance"] + 0.001:
        raise ValueError(f"Payment is more than the outstanding balance (₹{cust['balance']:g}).")
    return execute("INSERT INTO credit_txns(created_at,customer_id,kind,amount,note) VALUES(?,?,'payment',?,?)",
                   (now_str(), cid, amount, note))


def credit_history(shop_id, cid):
    return query("""SELECT t.id, t.created_at, t.kind, t.amount, COALESCE(t.note,'') AS note
                    FROM credit_txns t JOIN customers c ON c.id=t.customer_id
                    WHERE t.customer_id=? AND c.shop_id=? ORDER BY t.created_at DESC, t.id DESC""", (cid, shop_id))


def customer_sales(shop_id, cid):
    return query("""SELECT s.id, s.created_at, s.payment_type, s.total,
                    (SELECT GROUP_CONCAT(product_name || ' x' || printf('%g', qty), ', ')
                       FROM sale_items WHERE sale_id=s.id) AS items
                    FROM sales s WHERE s.customer_id=? AND s.shop_id=? ORDER BY s.created_at DESC""", (cid, shop_id))


def outstanding_total(shop_id):
    return sum(c["balance"] for c in list_customers(shop_id) if c["balance"] > 0)


def credit_ledger_all(shop_id):
    return query("""SELECT t.created_at, c.name AS customer, t.kind, t.amount, t.note FROM credit_txns t
                    JOIN customers c ON c.id=t.customer_id WHERE c.shop_id=? ORDER BY t.created_at DESC""", (shop_id,))


# --------------------------------------------------------------------------- customer shopping list (per browser session AND per shop)
def sl_get(shop_id, sess):
    return query("""SELECT l.product_id, p.name, p.price, p.unit, p.stock, p.location, l.qty,
                    ROUND(l.qty*p.price,2) AS line_total
                    FROM shopping_list l JOIN products p ON p.id=l.product_id
                    WHERE l.session_id=? AND p.shop_id=? ORDER BY p.name""", (sess, shop_id))


def sl_add(shop_id, sess, pid, qty):
    if not get_product(shop_id, pid):
        raise ValueError("That product is not sold by this shop.")
    execute("""INSERT INTO shopping_list(session_id,product_id,qty) VALUES(?,?,?)
               ON CONFLICT(session_id,product_id) DO UPDATE SET qty=qty+excluded.qty""", (sess, pid, float(qty)))


def sl_set(shop_id, sess, pid, qty):
    if float(qty) <= 0:
        sl_remove(shop_id, sess, pid)
    elif get_product(shop_id, pid):
        execute("""INSERT INTO shopping_list(session_id,product_id,qty) VALUES(?,?,?)
                   ON CONFLICT(session_id,product_id) DO UPDATE SET qty=excluded.qty""", (sess, pid, float(qty)))


def sl_remove(shop_id, sess, pid):
    execute("DELETE FROM shopping_list WHERE session_id=? AND product_id=? "
            "AND product_id IN (SELECT id FROM products WHERE shop_id=?)", (sess, pid, shop_id))


def sl_clear(shop_id, sess):
    execute("DELETE FROM shopping_list WHERE session_id=? AND product_id IN (SELECT id FROM products WHERE shop_id=?)",
            (sess, shop_id))


def sl_total(shop_id, sess):
    return sum(r["line_total"] for r in sl_get(shop_id, sess))
