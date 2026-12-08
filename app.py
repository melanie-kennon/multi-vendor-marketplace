"""
MarketPlace — Multi-Vendor Marketplace (DEMO)
Flask + SQLite only. Sample data is fictional. No real payments:
checkout is a demo only — it shows "Demo — no payment taken" and
never asks for card details.
"""
import os
import sqlite3
from datetime import date
from functools import wraps

from flask import (Flask, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "market-demo-secret-key-change-me"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "market.db")

ADMIN_EMAIL = "admin@market.com"
SELLER_EMAIL = "seller@market.com"
CUSTOMER_EMAIL = "demo@market.com"

# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript("""
        DROP TABLE IF EXISTS order_items;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS sellers;
        DROP TABLE IF EXISTS users;

        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            seller_id INTEGER,
            phone TEXT,
            FOREIGN KEY (seller_id) REFERENCES sellers (id)
        );
        CREATE TABLE sellers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT,
            phone TEXT,
            email TEXT
        );
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT,
            stock INTEGER NOT NULL,
            description TEXT,
            FOREIGN KEY (seller_id) REFERENCES sellers (id)
        );
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL,
            created TEXT,
            FOREIGN KEY (customer_id) REFERENCES users (id)
        );
        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            qty INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id),
            FOREIGN KEY (product_id) REFERENCES products (id),
            FOREIGN KEY (seller_id) REFERENCES sellers (id)
        );
    """)

    # --- fictional seed data (all names / numbers are made up) ---
    sellers = [
        # name, description, category, phone (fictional 336-555 range), email
        ("Maple & Main Goods", "Handmade home goods, kitchenware and linens for everyday living.",
         "Home Goods", "(336) 555-0201", "hello@maplemain.example.com"),
        ("Blue Ridge Bakery", "Small-batch breads, rolls and cookies, baked fresh each morning.",
         "Baked Goods", "(336) 555-0202", "hello@blueridgebakery.example.com"),
        ("Cedar Creek Crafts", "Handwoven baskets, wooden gifts and wall hangings made by hand.",
         "Handmade Crafts", "(336) 555-0203", "hello@cedarcreek.example.com"),
        ("Sunny Day Soap Co.", "Gentle soaps, lotions and bath soaks made with simple ingredients.",
         "Bath & Body", "(336) 555-0204", "hello@sunnydaysoap.example.com"),
        ("Pine Hollow Plants", "Houseplants, planters and easy-care greenery for every room.",
         "Plants", "(336) 555-0205", "hello@pinehollow.example.com"),
        ("Willow Creek Vintage", "Carefully chosen vintage clothes, lamps and home treasures.",
         "Vintage", "(336) 555-0206", "hello@willowcreek.example.com"),
    ]
    db.executemany(
        "INSERT INTO sellers (name, description, category, phone, email) "
        "VALUES (?, ?, ?, ?, ?)", sellers)

    pw_admin = generate_password_hash("admin123")
    pw_seller = generate_password_hash("seller123")
    pw_customer = generate_password_hash("demo123")
    users = [
        # name, email, password, role, seller_id, phone
        ("Market Admin", ADMIN_EMAIL, pw_admin, "Admin", None, "(336) 555-0200"),
        ("Maggie Lane", SELLER_EMAIL, pw_seller, "Seller", 1, "(336) 555-0201"),
        ("Demo Customer", CUSTOMER_EMAIL, pw_customer, "Customer", None, "(336) 555-0209"),
    ]
    db.executemany(
        "INSERT INTO users (name, email, password, role, seller_id, phone) "
        "VALUES (?, ?, ?, ?, ?, ?)", users)

    # (seller_id, name, price, category, stock, description)
    products = [
        (1, "Ceramic Coffee Mug", 14.00, "Home Goods", 25, "Hand-glazed ceramic mug, holds 12 oz."),
        (1, "Wooden Serving Board", 28.00, "Home Goods", 12, "Oak serving board with a leather hanging loop."),
        (1, "Linen Tea Towel Set", 18.00, "Home Goods", 20, "Set of 3 soft linen tea towels."),
        (2, "Sourdough Loaf", 9.00, "Baked Goods", 15, "Crusty sourdough loaf, baked this morning."),
        (2, "Cinnamon Rolls (4-pack)", 12.00, "Baked Goods", 18, "Four soft cinnamon rolls with vanilla icing."),
        (2, "Chocolate Chip Cookies (dozen)", 15.00, "Baked Goods", 10, "A dozen chewy chocolate chip cookies."),
        (3, "Handwoven Basket", 32.00, "Handmade Crafts", 8, "Woven storage basket with sturdy handles."),
        (3, "Wooden Birdhouse", 24.00, "Handmade Crafts", 10, "Cedar birdhouse, ready to hang in the garden."),
        (3, "Macrame Wall Hanging", 38.00, "Handmade Crafts", 6, "Hand-knotted cotton wall hanging, 24 inches wide."),
        (4, "Lavender Soap Bar", 7.00, "Bath & Body", 40, "Gentle lavender soap bar, 4 oz."),
        (4, "Shea Butter Lotion", 16.00, "Bath & Body", 22, "Rich shea butter body lotion, 8 oz bottle."),
        (4, "Relaxing Bath Soak", 13.00, "Bath & Body", 18, "Epsom salt bath soak with lavender and oats."),
        (5, "Potted Snake Plant", 22.00, "Plants", 14, "Snake plant in a 6-inch pot, very easy to care for."),
        (5, "Golden Pothos", 15.00, "Plants", 16, "Trailing golden pothos in a hanging pot."),
        (5, "Terracotta Planter", 19.00, "Plants", 20, "Classic terracotta planter with a drainage hole."),
        (6, "Vintage Denim Jacket", 45.00, "Vintage", 3, "1980s denim jacket, size M, in great shape."),
        (6, "Retro Table Lamp", 36.00, "Vintage", 4, "1970s ceramic table lamp, tested and working."),
        (6, "Antique Brass Clock", 58.00, "Vintage", 2, "Brass mantel clock, keeps time, one of a kind."),
    ]
    db.executemany(
        "INSERT INTO products (seller_id, name, price, category, stock, description) "
        "VALUES (?, ?, ?, ?, ?, ?)", products)

    # --- sample orders (totals are exact; they sum to $380.00) ---
    # (customer_id, total, status, created)
    orders = [
        (3, 51.00, "Delivered", "2026-12-01"),
        (3, 65.00, "Shipped", "2026-12-03"),
        (3, 77.00, "Processing", "2026-12-05"),
        (3, 91.00, "Delivered", "2026-12-06"),
        (3, 96.00, "Processing", "2026-12-07"),
    ]
    db.executemany(
        "INSERT INTO orders (customer_id, total, status, created) "
        "VALUES (?, ?, ?, ?)", orders)

    # (order_id, product_id, seller_id, qty, price)
    order_items = [
        # Order 1 — $51.00
        (1, 1, 1, 2, 14.00),   # 2 x Ceramic Coffee Mug = $28.00
        (1, 4, 2, 1, 9.00),    # 1 x Sourdough Loaf = $9.00
        (1, 10, 4, 2, 7.00),   # 2 x Lavender Soap Bar = $14.00
        # Order 2 — $65.00
        (2, 2, 1, 1, 28.00),   # Wooden Serving Board
        (2, 6, 2, 1, 15.00),   # Chocolate Chip Cookies
        (2, 13, 5, 1, 22.00),  # Potted Snake Plant
        # Order 3 — $77.00
        (3, 7, 3, 1, 32.00),   # Handwoven Basket
        (3, 16, 6, 1, 45.00),  # Vintage Denim Jacket
        # Order 4 — $91.00
        (4, 5, 2, 2, 12.00),   # 2 x Cinnamon Rolls = $24.00
        (4, 11, 4, 1, 16.00),  # Shea Butter Lotion
        (4, 14, 5, 1, 15.00),  # Golden Pothos
        (4, 17, 6, 1, 36.00),  # Retro Table Lamp
        # Order 5 — $96.00
        (5, 9, 3, 1, 38.00),   # Macrame Wall Hanging
        (5, 18, 6, 1, 58.00),  # Antique Brass Clock
    ]
    db.executemany(
        "INSERT INTO order_items (order_id, product_id, seller_id, qty, price) "
        "VALUES (?, ?, ?, ?, ?)", order_items)
    db.commit()


def ensure_db():
    if not os.path.exists(DATABASE):
        with app.app_context():
            init_db()


# ---------------------------------------------------------------- auth
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("user_role") != "Admin":
            flash("The Admin Panel is for admins only.")
            return redirect(url_for("shop"))
        return view(*args, **kwargs)
    return wrapped


def current_user():
    if "user_id" not in session:
        return None
    return get_db().execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()


def get_cart():
    return session.get("cart", {})


def cart_total(db, cart):
    total = 0.0
    for pid, qty in cart.items():
        row = db.execute("SELECT price FROM products WHERE id = ?",
                         (pid,)).fetchone()
        if row:
            total += row["price"] * qty
    return total


# ---------------------------------------------------------------- auth pages
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]
            return redirect(url_for("shop"))
        flash("Wrong email or password. Try one of the demo logins below.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------- shop
@app.route("/")
def shop():
    db = get_db()
    category = request.args.get("category", "")
    sellers = db.execute("SELECT * FROM sellers ORDER BY name").fetchall()
    if category:
        products = db.execute(
            "SELECT p.*, s.name AS seller_name FROM products p "
            "JOIN sellers s ON s.id = p.seller_id "
            "WHERE p.category = ? ORDER BY p.name", (category,)).fetchall()
    else:
        products = db.execute(
            "SELECT p.*, s.name AS seller_name FROM products p "
            "JOIN sellers s ON s.id = p.seller_id ORDER BY p.name").fetchall()
    categories = db.execute(
        "SELECT DISTINCT category FROM products ORDER BY category").fetchall()
    cart_count = sum(get_cart().values())
    return render_template("shop.html", sellers=sellers, products=products,
                           categories=categories, category=category,
                           cart_count=cart_count)


@app.route("/seller/<int:seller_id>")
def seller_storefront(seller_id):
    db = get_db()
    seller = db.execute("SELECT * FROM sellers WHERE id = ?",
                        (seller_id,)).fetchone()
    if seller is None:
        flash("That shop could not be found.")
        return redirect(url_for("shop"))
    products = db.execute(
        "SELECT * FROM products WHERE seller_id = ? ORDER BY name",
        (seller_id,)).fetchall()
    sold = db.execute(
        "SELECT COALESCE(SUM(qty), 0) AS n FROM order_items "
        "WHERE seller_id = ?", (seller_id,)).fetchone()["n"]
    return render_template("seller.html", seller=seller, products=products,
                           sold=sold, cart_count=sum(get_cart().values()))


# ---------------------------------------------------------------- cart
@app.route("/cart")
def cart():
    db = get_db()
    cart = get_cart()
    items = []
    for pid, qty in cart.items():
        row = db.execute(
            "SELECT p.*, s.name AS seller_name FROM products p "
            "JOIN sellers s ON s.id = p.seller_id WHERE p.id = ?",
            (pid,)).fetchone()
        if row:
            items.append({"product": row, "qty": qty,
                          "line_total": row["price"] * qty})
    total = sum(i["line_total"] for i in items)
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?",
                         (product_id,)).fetchone()
    if product is None:
        flash("That product could not be found.")
        return redirect(url_for("shop"))
    cart = get_cart()
    key = str(product_id)
    if cart.get(key, 0) >= product["stock"]:
        flash("Sorry, that item is out of stock.")
    else:
        cart[key] = cart.get(key, 0) + 1
        session["cart"] = cart
        flash(f"Added {product['name']} to your cart.")
    return redirect(request.form.get("next") or url_for("cart"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(str(product_id), None)
    session["cart"] = cart
    flash("Removed from your cart.")
    return redirect(url_for("cart"))


# ---------------------------------------------------------------- checkout (demo only)
@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    db = get_db()
    cart = get_cart()
    if not cart:
        flash("Your cart is empty — add something first.")
        return redirect(url_for("shop"))
    items = []
    for pid, qty in cart.items():
        row = db.execute(
            "SELECT p.*, s.name AS seller_name FROM products p "
            "JOIN sellers s ON s.id = p.seller_id WHERE p.id = ?",
            (pid,)).fetchone()
        if row:
            items.append({"product": row, "qty": qty,
                          "line_total": row["price"] * qty})
    total = sum(i["line_total"] for i in items)
    if request.method == "POST":
        cur = db.execute(
            "INSERT INTO orders (customer_id, total, status, created) "
            "VALUES (?, ?, 'Processing', ?)",
            (session["user_id"], total, date.today().isoformat()))
        order_id = cur.lastrowid
        for item in items:
            p = item["product"]
            db.execute(
                "INSERT INTO order_items (order_id, product_id, seller_id, qty, price) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, p["id"], p["seller_id"], item["qty"], p["price"]))
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?",
                       (item["qty"], p["id"]))
        db.commit()
        session["cart"] = {}
        flash(f"Demo order #{order_id} placed — no payment was taken.")
        return redirect(url_for("orders"))
    return render_template("checkout.html", items=items, total=total)


# ---------------------------------------------------------------- orders
@app.route("/orders")
@login_required
def orders():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM orders WHERE customer_id = ? ORDER BY id DESC",
        (session["user_id"],)).fetchall()
    order_list = []
    for o in rows:
        items = db.execute(
            "SELECT oi.*, p.name AS product_name, s.name AS seller_name "
            "FROM order_items oi "
            "JOIN products p ON p.id = oi.product_id "
            "JOIN sellers s ON s.id = oi.seller_id "
            "WHERE oi.order_id = ?", (o["id"],)).fetchall()
        order_list.append({"order": o, "order_items": items})
    return render_template("orders.html", order_list=order_list)


# ---------------------------------------------------------------- admin
@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    total_orders = db.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"]
    total_sales = db.execute(
        "SELECT COALESCE(SUM(total), 0) t FROM orders").fetchone()["t"]
    total_products = db.execute(
        "SELECT COUNT(*) c FROM products").fetchone()["c"]
    total_sellers = db.execute(
        "SELECT COUNT(*) c FROM sellers").fetchone()["c"]
    seller_sales = db.execute(
        "SELECT s.id, s.name, s.category, "
        "COALESCE(SUM(oi.qty * oi.price), 0) AS sales, "
        "COALESCE(SUM(oi.qty), 0) AS items_sold, "
        "(SELECT COUNT(*) FROM products p WHERE p.seller_id = s.id) AS product_count "
        "FROM sellers s LEFT JOIN order_items oi ON oi.seller_id = s.id "
        "GROUP BY s.id ORDER BY sales DESC").fetchall()
    orders = db.execute(
        "SELECT o.*, u.name AS customer_name FROM orders o "
        "JOIN users u ON u.id = o.customer_id ORDER BY o.id DESC").fetchall()
    return render_template("admin.html", total_orders=total_orders,
                           total_sales=total_sales,
                           total_products=total_products,
                           total_sellers=total_sellers,
                           seller_sales=seller_sales, orders=orders)


# ---------------------------------------------------------------- seller dashboard
@app.route("/seller-dashboard")
@login_required
def seller_dashboard():
    user = current_user()
    if user["role"] != "Seller" or not user["seller_id"]:
        flash("The seller dashboard is for sellers only.")
        return redirect(url_for("shop"))
    db = get_db()
    seller = db.execute("SELECT * FROM sellers WHERE id = ?",
                        (user["seller_id"],)).fetchone()
    products = db.execute(
        "SELECT * FROM products WHERE seller_id = ? ORDER BY name",
        (seller["id"],)).fetchall()
    sales = db.execute(
        "SELECT COALESCE(SUM(qty * price), 0) t, COALESCE(SUM(qty), 0) n "
        "FROM order_items WHERE seller_id = ?", (seller["id"],)).fetchone()
    items = db.execute(
        "SELECT oi.*, o.id AS order_id, o.created, o.status, "
        "p.name AS product_name FROM order_items oi "
        "JOIN orders o ON o.id = oi.order_id "
        "JOIN products p ON p.id = oi.product_id "
        "WHERE oi.seller_id = ? ORDER BY o.id DESC",
        (seller["id"],)).fetchall()
    return render_template("seller_dashboard.html", seller=seller,
                           products=products, sales=sales, items=items)


if __name__ == "__main__":
    ensure_db()
    app.run(debug=True)
