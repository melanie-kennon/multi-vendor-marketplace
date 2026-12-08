# MarketPlace — Multi-Vendor Marketplace (DEMO)

A marketplace where lots of sellers sell in one shop. Each seller has
their own storefront page with their products; customers browse all
products, add items from different sellers to ONE cart, and check out
once. The admin sees every order and the sales for each seller.
Built with Flask + Python + SQLite only.

**This is a DEMO.** All sellers, products, phone numbers and orders are
fictional sample data only. There are no real payments in this project —
checkout is a demo only: it shows "Demo — no payment taken", never asks
for card details, and placing an order only records it in the demo
database.

## Demo logins

| Role | Email | Password |
|---|---|---|
| Admin | `admin@market.com` | `admin123` |
| Seller (Maple & Main Goods) | `seller@market.com` | `seller123` |
| Customer | `demo@market.com` | `demo123` |

## How to run

```bash
pip install -r requirements.txt
python3 app.py
```

Then open **http://127.0.0.1:5000** in your browser. You can browse the
shop without logging in; log in with one of the demo logins above to
check out, see your orders, or use the admin and seller pages.

Tip: if your system Python refuses `pip install` (externally managed
environment), use a virtual environment first:

```bash
python3 -m venv venv
source venv/bin/activate   # on Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

The database (`market.db`) is created automatically on first run with
fictional sample data. Delete `market.db` and restart the app to reset
the sample data.

## What it does

- **Shop homepage** (`/`) — all 18 products from all 6 sellers, with
  seller cards, a category filter, and one shared cart.
- **Seller storefronts** (`/seller/<id>`) — each seller's own page with
  their products, contact details and items sold.
- **Cart** (`/cart`) — add items from different sellers to one cart,
  remove items, see the total.
- **Checkout** (`/checkout`, demo only) — shows "Demo — no payment
  taken", never asks for card details; placing the order records it,
  splits it per seller, and lowers the stock.
- **My Orders** (`/orders`) — the signed-in customer's orders, with the
  items and the seller of each item.
- **Admin Panel** (`/admin`, admin only) — total orders and sales,
  sales per seller, product counts, and a table of all orders.
- **Seller Dashboard** (`/seller-dashboard`, seller only) — the seller's
  own sales total, items sold, products, and the orders that include
  their items.

## Sample data

Fictional only: 6 sellers, 18 products (3 per seller), 3 users and
5 orders worth **$380.00** in total ($51.00 + $65.00 + $77.00 + $91.00
+ $96.00). Sales per seller: Willow Creek Vintage $139.00, Cedar Creek
Crafts $70.00, Maple & Main Goods $56.00, Blue Ridge Bakery $48.00,
Pine Hollow Plants $37.00, Sunny Day Soap Co. $30.00. Phone numbers in
the sample data are fictional, in the (336) 555-xxxx range.

Sellers: Maple & Main Goods (Home Goods), Blue Ridge Bakery (Baked
Goods), Cedar Creek Crafts (Handmade Crafts), Sunny Day Soap Co. (Bath
& Body), Pine Hollow Plants (Plants), Willow Creek Vintage (Vintage).

## How to run the tests

```bash
python3 -m pytest test_app.py -v
```

Or, without pytest:

```bash
python3 -m unittest test_app -v
```

## Files

- `app.py` — the whole Flask app: routes, SQLite database, sample data.
- `templates/` — Jinja templates (Bootstrap via CDN).
- `requirements.txt` — Flask only.
- `test_app.py` — tests using the Flask test client.

## Built by

Melanie Kennon — junior Python developer. Flask, Python and SQLite.
