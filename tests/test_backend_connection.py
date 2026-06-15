import pytest
from database.queries import (
    get_user_by_id,
    get_summary_stats,
    get_recent_transactions,
    get_category_breakdown,
)


# ------------------------------------------------------------------ #
# get_user_by_id                                                      #
# ------------------------------------------------------------------ #

def test_get_user_by_id_found(app, seed_user):
    with app.app_context():
        user = get_user_by_id(seed_user)
    assert user is not None
    assert user["name"] == "Demo User"
    assert user["email"] == "demo@spendly.com"
    assert "member_since" in user
    assert user["member_since"] != ""


def test_get_user_by_id_not_found(app):
    with app.app_context():
        assert get_user_by_id(99999) is None


# ------------------------------------------------------------------ #
# get_summary_stats                                                   #
# ------------------------------------------------------------------ #

def test_get_summary_stats_with_expenses(app, seed_user):
    with app.app_context():
        stats = get_summary_stats(seed_user)
    assert stats["total_spent"] == "₹355.99"
    assert stats["transaction_count"] == 8
    assert stats["top_category"] == "Bills"


def test_get_summary_stats_no_expenses(app, empty_user):
    with app.app_context():
        stats = get_summary_stats(empty_user)
    assert stats == {"total_spent": "₹0.00", "transaction_count": 0, "top_category": "—"}


# ------------------------------------------------------------------ #
# get_recent_transactions                                             #
# ------------------------------------------------------------------ #

def test_get_recent_transactions_with_expenses(app, seed_user):
    with app.app_context():
        txns = get_recent_transactions(seed_user)
    assert len(txns) == 8
    # newest first: 2026-06-15
    assert "15" in txns[0]["date"]
    assert "Jun 2026" in txns[0]["date"]
    for tx in txns:
        assert "date" in tx
        assert "description" in tx
        assert "category" in tx
        assert "amount" in tx
        assert "₹" in tx["amount"]


def test_get_recent_transactions_no_expenses(app, empty_user):
    with app.app_context():
        assert get_recent_transactions(empty_user) == []


def test_get_recent_transactions_respects_limit(app, seed_user):
    with app.app_context():
        txns = get_recent_transactions(seed_user, limit=3)
    assert len(txns) == 3


# ------------------------------------------------------------------ #
# get_category_breakdown                                              #
# ------------------------------------------------------------------ #

def test_get_category_breakdown_with_expenses(app, seed_user):
    with app.app_context():
        cats = get_category_breakdown(seed_user)
    assert len(cats) == 7
    # ordered by total desc — Bills (120.00) is highest
    assert cats[0]["name"] == "Bills"
    for cat in cats:
        assert "name" in cat
        assert "total" in cat
        assert "pct" in cat
        assert "₹" in cat["total"]
        assert isinstance(cat["pct"], int)
    assert sum(c["pct"] for c in cats) == 100


def test_get_category_breakdown_no_expenses(app, empty_user):
    with app.app_context():
        assert get_category_breakdown(empty_user) == []


# ------------------------------------------------------------------ #
# /profile route                                                      #
# ------------------------------------------------------------------ #

def test_profile_unauthenticated(client):
    resp = client.get("/profile")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_profile_authenticated_seed_user(client, seed_user):
    with client.session_transaction() as sess:
        sess["user_id"] = seed_user
        sess["user_name"] = "Demo User"
    resp = client.get("/profile")
    assert resp.status_code == 200
    body = resp.data.decode()
    assert "Demo User" in body
    assert "demo@spendly.com" in body
    assert "₹" in body
    assert "Bills" in body
    assert "₹355.99" in body
    assert body.count("<tr") >= 8  # at least 8 transaction rows (+ header)


def test_profile_authenticated_empty_user(client, empty_user):
    with client.session_transaction() as sess:
        sess["user_id"] = empty_user
        sess["user_name"] = "Empty User"
    resp = client.get("/profile")
    assert resp.status_code == 200
    assert "₹0.00" in resp.data.decode()
