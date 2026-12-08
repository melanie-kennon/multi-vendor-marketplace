"""Tests for MarketPlace — Multi-Vendor Marketplace demo.
Run with:  python3 -m pytest test_app.py -v   or   python3 test_app.py
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_module  # noqa: E402

TEST_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_market.db")


@pytest.fixture()
def client():
    app_module.DATABASE = TEST_DB
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    app_module.app.config["TESTING"] = True
    with app_module.app.app_context():
        app_module.init_db()
    with app_module.app.test_client() as c:
        yield c
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


def login(client, email, password):
    return client.post("/login",
                       data={"email": email, "password": password},
                       follow_redirects=True)


def login_customer(client):
    return login(client, "demo@market.com", "demo123")


def login_admin(client):
    return login(client, "admin@market.com", "admin123")


def login_seller(client):
    return login(client, "seller@market.com", "seller123")


def test_login_page_loads(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert b"MarketPlace" in r.data
    assert b"admin@market.com" in r.data
    assert b"seller@market.com" in r.data
    assert b"demo@market.com" in r.data


def test_wrong_login_fails(client):
    r = client.post("/login",
                    data={"email": "demo@market.com", "password": "wrong"},
                    follow_redirects=True)
    assert b"Wrong email or password" in r.data


def test_admin_login_works(client):
    r = login_admin(client)
    assert r.status_code == 200
    assert b"MarketPlace" in r.data
    assert b"Ceramic Coffee Mug" in r.data  # redirected to the shop


def test_seller_login_works(client):
    r = login_seller(client)
    assert r.status_code == 200
    assert b"Seller Dashboard" in r.data


def test_customer_login_works(client):
    r = login_customer(client)
    assert r.status_code == 200
    assert b"My Orders" in r.data


def test_shop_page_loads_and_lists_products(client):
    r = client.get("/")
    assert r.status_code == 200
    for name in [b"Ceramic Coffee Mug", b"Sourdough Loaf",
                 b"Handwoven Basket", b"Lavender Soap Bar",
                 b"Potted Snake Plant", b"Vintage Denim Jacket"]:
        assert name in r.data
    for seller in [b"Maple &amp; Main Goods", b"Blue Ridge Bakery",
                   b"Cedar Creek Crafts", b"Sunny Day Soap Co.",
                   b"Pine Hollow Plants", b"Willow Creek Vintage"]:
        assert seller in r.data


def test_seller_storefront_loads(client):
    r = client.get("/seller/2")
    assert r.status_code == 200
    assert b"Blue Ridge Bakery" in r.data
    assert b"Sourdough Loaf" in r.data
    assert b"Cinnamon Rolls" in r.data


def test_add_to_cart_works(client):
    r = client.post("/cart/add/1", data={"next": "/cart"},
                    follow_redirects=True)
    assert r.status_code == 200
    assert b"Ceramic Coffee Mug" in r.data
    assert b"14.00" in r.data


def test_remove_from_cart_works(client):
    client.post("/cart/add/1", data={"next": "/cart"}, follow_redirects=True)
    r = client.post("/cart/remove/1", follow_redirects=True)
    assert r.status_code == 200
    assert b"Your cart is empty" in r.data


def test_checkout_requires_login(client):
    client.post("/cart/add/1", data={"next": "/cart"}, follow_redirects=True)
    r = client.get("/checkout", follow_redirects=False)
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]


def test_checkout_page_is_demo_only(client):
    login_customer(client)
    client.post("/cart/add/1", data={"next": "/cart"}, follow_redirects=True)
    r = client.get("/checkout")
    assert r.status_code == 200
    assert b"Demo" in r.data
    assert b"no payment taken" in r.data


def test_checkout_creates_order(client):
    login_customer(client)
    client.post("/cart/add/1", data={"next": "/cart"}, follow_redirects=True)
    client.post("/cart/add/4", data={"next": "/cart"}, follow_redirects=True)
    r = client.post("/checkout", follow_redirects=True)
    assert r.status_code == 200
    assert b"Ceramic Coffee Mug" in r.data
    assert b"Sourdough Loaf" in r.data
    assert b"23.00" in r.data  # 14.00 + 9.00 demo order total


def test_orders_page_shows_orders(client):
    login_customer(client)
    r = client.get("/orders")
    assert r.status_code == 200
    assert b"Order #1" in r.data
    assert b"Order #5" in r.data
    assert b"51.00" in r.data
    assert b"Antique Brass Clock" in r.data


def test_admin_page_requires_admin(client):
    login_customer(client)
    r = client.get("/admin", follow_redirects=True)
    assert b"Sales per seller" not in r.data
    assert b"admins only" in r.data


def test_admin_page_shows_sales_per_seller(client):
    login_admin(client)
    r = client.get("/admin")
    assert r.status_code == 200
    assert b"Admin Panel" in r.data
    assert b"380.00" in r.data  # total sales of the 5 sample orders
    assert b"Willow Creek Vintage" in r.data
    assert b"139.00" in r.data  # Willow Creek Vintage sales


def test_seller_dashboard_shows_own_sales(client):
    login_seller(client)
    r = client.get("/seller-dashboard")
    assert r.status_code == 200
    assert b"Maple &amp; Main Goods" in r.data
    assert b"56.00" in r.data  # Maple & Main Goods sales
    assert b"Ceramic Coffee Mug" in r.data


def test_logout_returns_to_login(client):
    login_customer(client)
    r = client.get("/logout", follow_redirects=True)
    assert b"Log in" in r.data


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
