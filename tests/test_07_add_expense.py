"""
tests/test_07_add_expense.py

Tests for Step 07 — Add Expense feature.

Covers:
  - Auth guard: unauthenticated GET and POST redirect to /login
  - GET: form renders with all required fields and all 7 category options
  - POST valid: expense inserted into DB, redirect to /profile
  - POST valid: blank description stored as None (not empty string)
  - POST invalid amount: zero, negative, empty, non-numeric → 200 + error
  - POST invalid date: bad format strings → 200 + error
  - POST invalid category: unknown category → 200 + error
  - Sticky form: previously entered values re-populated on validation error
  - DB side effect: correct user_id, amount, category, date, description persisted
  - Isolation: a second user's POST does not appear in the first user's expenses
"""

import pytest
from werkzeug.security import generate_password_hash
import database.db as db_module
from database.db import get_db, init_db, create_user


# ================================================================== #
# Fixtures                                                            #
# ================================================================== #

@pytest.fixture
def app(tmp_path):
    from app import app as flask_app
    original_path = db_module.DB_PATH
    db_module.DB_PATH = str(tmp_path / "test.db")
    flask_app.config["TESTING"] = True
    flask_app.config["SECRET_KEY"] = "test-secret"
    with flask_app.app_context():
        init_db()
    yield flask_app
    db_module.DB_PATH = original_path


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def registered_user(app):
    """Creates a user and returns (user_id, email, password)."""
    email = "addtest@spendly.com"
    password = "securepass1"
    with app.app_context():
        uid = create_user("Add Tester", email, generate_password_hash(password))
    return uid, email, password


@pytest.fixture
def auth_client(client, registered_user):
    """Client with a logged-in session for registered_user."""
    uid, email, password = registered_user
    with client.session_transaction() as sess:
        sess["user_id"] = uid
        sess["user_name"] = "Add Tester"
    return client, uid


# ================================================================== #
# Auth guard                                                          #
# ================================================================== #

class TestAddExpenseAuthGuard:

    def test_unauthenticated_get_redirects_to_login(self, client):
        resp = client.get("/expenses/add")
        assert resp.status_code == 302, (
            "Unauthenticated GET /expenses/add must redirect (302), not return 200"
        )
        assert "/login" in resp.headers["Location"], (
            "Unauthenticated GET /expenses/add must redirect to /login"
        )

    def test_unauthenticated_post_redirects_to_login(self, client):
        resp = client.post("/expenses/add", data={
            "amount": "50.00",
            "category": "Food",
            "date": "2026-06-10",
            "description": "Lunch",
        })
        assert resp.status_code == 302, (
            "Unauthenticated POST /expenses/add must redirect (302), not process data"
        )
        assert "/login" in resp.headers["Location"], (
            "Unauthenticated POST /expenses/add must redirect to /login"
        )

    def test_unauthenticated_get_does_not_render_form(self, client):
        resp = client.get("/expenses/add", follow_redirects=True)
        assert b"Add Expense" not in resp.data or b"login" in resp.data.lower(), (
            "Unauthenticated access must not render the add-expense form"
        )


# ================================================================== #
# GET /expenses/add — form rendering                                  #
# ================================================================== #

class TestAddExpenseGetForm:

    def test_authenticated_get_returns_200(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert resp.status_code == 200, (
            "Authenticated GET /expenses/add must return 200 OK"
        )

    def test_form_contains_amount_field(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b'name="amount"' in resp.data, (
            "Add-expense form must contain an input with name='amount'"
        )

    def test_form_contains_category_field(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b'name="category"' in resp.data, (
            "Add-expense form must contain a select with name='category'"
        )

    def test_form_contains_date_field(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b'name="date"' in resp.data, (
            "Add-expense form must contain an input with name='date'"
        )

    def test_form_contains_description_field(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b'name="description"' in resp.data, (
            "Add-expense form must contain a textarea with name='description'"
        )

    def test_page_contains_add_expense_heading(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b"Add Expense" in resp.data, (
            "The add-expense page must contain the heading 'Add Expense'"
        )

    def test_all_seven_categories_present(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        body = resp.data.decode()
        for category in ("Food", "Transport", "Bills", "Health",
                         "Entertainment", "Shopping", "Other"):
            assert category in body, (
                f"Category option '{category}' must appear in the add-expense form"
            )

    def test_form_posts_to_expenses_add_route(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b"/expenses/add" in resp.data, (
            "The form action must point to the /expenses/add endpoint"
        )

    def test_form_method_is_post(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        assert b'method="POST"' in resp.data or b"method='POST'" in resp.data or b'method="post"' in resp.data, (
            "The form must use POST method"
        )

    def test_get_has_no_error_message_by_default(self, auth_client):
        client, _ = auth_client
        resp = client.get("/expenses/add")
        # The error div has class 'auth-error'; on a fresh GET there should be none
        assert b"auth-error" not in resp.data, (
            "A fresh GET to /expenses/add must not display any error message"
        )


# ================================================================== #
# POST /expenses/add — valid submission                               #
# ================================================================== #

class TestAddExpensePostValid:

    def test_valid_post_redirects_to_profile(self, auth_client, app):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "42.50",
            "category": "Food",
            "date": "2026-06-10",
            "description": "Groceries",
        })
        assert resp.status_code == 302, (
            "A valid expense POST must return a 302 redirect"
        )
        assert "/profile" in resp.headers["Location"], (
            "A valid expense POST must redirect to /profile"
        )

    def test_valid_post_inserts_row_in_db(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "99.99",
            "category": "Shopping",
            "date": "2026-06-12",
            "description": "New jacket",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ? AND amount = ? AND category = ?",
                (uid, 99.99, "Shopping"),
            ).fetchone()
            conn.close()
        assert row is not None, (
            "A valid POST must insert a row into the expenses table"
        )

    def test_valid_post_stores_correct_user_id(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "15.00",
            "category": "Transport",
            "date": "2026-06-14",
            "description": "Bus fare",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT user_id FROM expenses WHERE category = ? AND amount = ?",
                ("Transport", 15.00),
            ).fetchone()
            conn.close()
        assert row["user_id"] == uid, (
            "The inserted expense must have the logged-in user's user_id"
        )

    def test_valid_post_stores_correct_amount(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "123.45",
            "category": "Bills",
            "date": "2026-06-01",
            "description": "Electricity",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT amount FROM expenses WHERE user_id = ? AND category = ?",
                (uid, "Bills"),
            ).fetchone()
            conn.close()
        assert row["amount"] == 123.45, (
            "The inserted expense must store the exact amount submitted"
        )

    def test_valid_post_stores_correct_category(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "30.00",
            "category": "Health",
            "date": "2026-06-08",
            "description": "Dentist",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT category FROM expenses WHERE user_id = ? AND amount = ?",
                (uid, 30.00),
            ).fetchone()
            conn.close()
        assert row["category"] == "Health", (
            "The inserted expense must store the exact category submitted"
        )

    def test_valid_post_stores_correct_date(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "55.00",
            "category": "Entertainment",
            "date": "2026-06-20",
            "description": "Concert",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT date FROM expenses WHERE user_id = ? AND amount = ?",
                (uid, 55.00),
            ).fetchone()
            conn.close()
        assert row["date"] == "2026-06-20", (
            "The inserted expense must store the exact YYYY-MM-DD date submitted"
        )

    def test_valid_post_stores_correct_description(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "8.50",
            "category": "Other",
            "date": "2026-06-22",
            "description": "Parking meter",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT description FROM expenses WHERE user_id = ? AND amount = ?",
                (uid, 8.50),
            ).fetchone()
            conn.close()
        assert row["description"] == "Parking meter", (
            "The inserted expense must store the exact description submitted"
        )

    def test_blank_description_stored_as_none(self, auth_client, app):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "20.00",
            "category": "Food",
            "date": "2026-06-25",
            "description": "",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT description FROM expenses WHERE user_id = ? AND amount = ?",
                (uid, 20.00),
            ).fetchone()
            conn.close()
        assert row["description"] is None, (
            "A blank description field must be stored as NULL (None), not an empty string"
        )

    def test_valid_post_with_decimal_amount(self, auth_client, app):
        client, uid = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "0.01",
            "category": "Other",
            "date": "2026-06-26",
            "description": "Minimum spend",
        })
        assert resp.status_code == 302, (
            "The minimum positive amount 0.01 must be accepted and redirect"
        )

    def test_each_category_can_be_submitted_successfully(self, auth_client, app):
        client, uid = auth_client
        valid_categories = [
            "Food", "Transport", "Bills", "Health",
            "Entertainment", "Shopping", "Other",
        ]
        for i, cat in enumerate(valid_categories):
            resp = client.post("/expenses/add", data={
                "amount": str(10.00 + i),
                "category": cat,
                "date": "2026-06-01",
                "description": f"Test {cat}",
            })
            assert resp.status_code == 302, (
                f"Category '{cat}' must be accepted as valid; expected 302 redirect"
            )


# ================================================================== #
# POST /expenses/add — invalid amount                                 #
# ================================================================== #

class TestAddExpenseInvalidAmount:

    @pytest.mark.parametrize("bad_amount", [
        "0",       # zero is not positive
        "0.00",    # zero as float string
        "-1",      # negative integer
        "-0.01",   # negative decimal
        "-100",    # large negative
        "",        # empty string
        "abc",     # non-numeric text
        "twelve",  # word
        "12.3.4",  # malformed float
        " ",       # whitespace only
        "1e99",    # scientific notation (may or may not be accepted; spec says positive number)
    ])
    def test_invalid_amount_returns_200(self, auth_client, bad_amount):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": bad_amount,
            "category": "Food",
            "date": "2026-06-10",
            "description": "Test",
        })
        # zero, negative, empty, non-numeric all treated as invalid; only scientific
        # notation that parses to > 0 might be accepted — we test the spec-defined cases
        if bad_amount in ("0", "0.00", "-1", "-0.01", "-100", "", "abc", "twelve", "12.3.4", " "):
            assert resp.status_code == 200, (
                f"Invalid amount {bad_amount!r} must re-render the form (200), not redirect"
            )

    @pytest.mark.parametrize("bad_amount", [
        "0", "0.00", "-1", "-0.01", "", "abc", "twelve", "12.3.4",
    ])
    def test_invalid_amount_shows_error_message(self, auth_client, bad_amount):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": bad_amount,
            "category": "Food",
            "date": "2026-06-10",
            "description": "Test",
        })
        body = resp.data.decode()
        # The spec says: "Amount must be a positive number."
        assert "amount" in body.lower() or "positive" in body.lower() or "error" in body.lower(), (
            f"Invalid amount {bad_amount!r} must render an error message on the page"
        )

    @pytest.mark.parametrize("bad_amount", [
        "0", "-5", "", "not-a-number",
    ])
    def test_invalid_amount_does_not_insert_db_row(self, auth_client, app, bad_amount):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": bad_amount,
            "category": "Food",
            "date": "2026-06-10",
            "description": "Should not be inserted",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ? AND description = ?",
                (uid, "Should not be inserted"),
            ).fetchone()
            conn.close()
        assert row is None, (
            f"Invalid amount {bad_amount!r} must not insert any row into the expenses table"
        )


# ================================================================== #
# POST /expenses/add — invalid date                                   #
# ================================================================== #

class TestAddExpenseInvalidDate:

    @pytest.mark.parametrize("bad_date", [
        "",              # empty
        "not-a-date",    # garbage string
        "2026/06/10",    # wrong separator
        "10-06-2026",    # wrong order (DD-MM-YYYY)
        "06/10/2026",    # US format
        "2026-13-01",    # month 13
        "2026-06-32",    # day 32
        "2026-00-01",    # month 0
        "abcd-ef-gh",    # all non-numeric
    ])
    def test_invalid_date_returns_200(self, auth_client, bad_date):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "25.00",
            "category": "Food",
            "date": bad_date,
            "description": "Test",
        })
        assert resp.status_code == 200, (
            f"Invalid date {bad_date!r} must re-render the form (200), not redirect"
        )

    @pytest.mark.parametrize("bad_date", [
        "", "not-a-date", "2026/06/10", "2026-13-01",
    ])
    def test_invalid_date_shows_error_message(self, auth_client, bad_date):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "25.00",
            "category": "Food",
            "date": bad_date,
            "description": "Test",
        })
        body = resp.data.decode()
        assert "date" in body.lower() or "valid" in body.lower() or "error" in body.lower(), (
            f"Invalid date {bad_date!r} must display an error message on the page"
        )

    @pytest.mark.parametrize("bad_date", [
        "", "not-a-date", "2026/06/10",
    ])
    def test_invalid_date_does_not_insert_db_row(self, auth_client, app, bad_date):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "25.00",
            "category": "Food",
            "date": bad_date,
            "description": "Bad date no insert",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ? AND description = ?",
                (uid, "Bad date no insert"),
            ).fetchone()
            conn.close()
        assert row is None, (
            f"Invalid date {bad_date!r} must not insert any row into the expenses table"
        )


# ================================================================== #
# POST /expenses/add — invalid category                               #
# ================================================================== #

class TestAddExpenseInvalidCategory:

    @pytest.mark.parametrize("bad_category", [
        "",                    # empty / no selection
        "food",                # wrong case
        "FOOD",                # all caps
        "Groceries",           # plausible but not in the list
        "Unknown",             # totally unknown
        "food; DROP TABLE expenses;",   # SQL injection attempt
        "Transport ",          # trailing space
    ])
    def test_invalid_category_returns_200(self, auth_client, bad_category):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "15.00",
            "category": bad_category,
            "date": "2026-06-10",
            "description": "Test",
        })
        assert resp.status_code == 200, (
            f"Invalid category {bad_category!r} must re-render the form (200), not redirect"
        )

    @pytest.mark.parametrize("bad_category", [
        "", "food", "Groceries", "Unknown",
    ])
    def test_invalid_category_shows_error_message(self, auth_client, bad_category):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "15.00",
            "category": bad_category,
            "date": "2026-06-10",
            "description": "Test",
        })
        body = resp.data.decode()
        assert "category" in body.lower() or "valid" in body.lower() or "error" in body.lower(), (
            f"Invalid category {bad_category!r} must display an error message"
        )

    @pytest.mark.parametrize("bad_category", [
        "", "food", "Groceries",
    ])
    def test_invalid_category_does_not_insert_db_row(self, auth_client, app, bad_category):
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "15.00",
            "category": bad_category,
            "date": "2026-06-10",
            "description": "Bad category no insert",
        })
        with app.app_context():
            conn = get_db()
            row = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ? AND description = ?",
                (uid, "Bad category no insert"),
            ).fetchone()
            conn.close()
        assert row is None, (
            f"Invalid category {bad_category!r} must not insert any row into the expenses table"
        )

    def test_sql_injection_category_does_not_damage_db(self, auth_client, app):
        """Parameterized queries must handle SQL injection attempts safely."""
        client, uid = auth_client
        client.post("/expenses/add", data={
            "amount": "10.00",
            "category": "Food; DROP TABLE expenses;--",
            "date": "2026-06-10",
            "description": "Injection attempt",
        })
        with app.app_context():
            conn = get_db()
            # The expenses table must still exist (not dropped)
            result = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='expenses'"
            ).fetchone()
            conn.close()
        assert result is not None, (
            "SQL injection via category field must not drop or damage the expenses table"
        )


# ================================================================== #
# Sticky form — values preserved on validation error                  #
# ================================================================== #

class TestAddExpenseStickyForm:

    def test_sticky_amount_preserved_on_invalid_date(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "77.77",
            "category": "Food",
            "date": "not-a-date",
            "description": "Sticky test",
        })
        assert b"77.77" in resp.data, (
            "On a date validation error, the submitted amount must be echoed back in the form"
        )

    def test_sticky_category_preserved_on_invalid_amount(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "-5",
            "category": "Transport",
            "date": "2026-06-10",
            "description": "Sticky category test",
        })
        assert b"Transport" in resp.data, (
            "On an amount validation error, the submitted category must be echoed back in the form"
        )

    def test_sticky_date_preserved_on_invalid_amount(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "",
            "category": "Bills",
            "date": "2026-06-18",
            "description": "Sticky date test",
        })
        assert b"2026-06-18" in resp.data, (
            "On an amount validation error, the submitted date must be echoed back in the form"
        )

    def test_sticky_description_preserved_on_invalid_amount(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "abc",
            "category": "Health",
            "date": "2026-06-10",
            "description": "My sticky description",
        })
        assert b"My sticky description" in resp.data, (
            "On an amount validation error, the submitted description must be echoed back in the form"
        )

    def test_sticky_amount_preserved_on_invalid_category(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "33.33",
            "category": "UnknownCategory",
            "date": "2026-06-10",
            "description": "Sticky amount for category error",
        })
        assert b"33.33" in resp.data, (
            "On a category validation error, the submitted amount must be echoed back in the form"
        )

    def test_sticky_date_preserved_on_invalid_category(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "50.00",
            "category": "Groceries",
            "date": "2026-06-15",
            "description": "Check date stickiness",
        })
        assert b"2026-06-15" in resp.data, (
            "On a category validation error, the submitted date must be echoed back in the form"
        )

    def test_sticky_description_preserved_on_invalid_date(self, auth_client):
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "12.00",
            "category": "Other",
            "date": "2026/06/10",
            "description": "Preserved description value",
        })
        assert b"Preserved description value" in resp.data, (
            "On a date validation error, the submitted description must be echoed back in the form"
        )

    def test_form_still_has_all_category_options_on_error(self, auth_client):
        """Even after a validation failure, all 7 category options must still appear."""
        client, _ = auth_client
        resp = client.post("/expenses/add", data={
            "amount": "-1",
            "category": "Food",
            "date": "2026-06-10",
            "description": "Test category options on error",
        })
        body = resp.data.decode()
        for category in ("Food", "Transport", "Bills", "Health",
                         "Entertainment", "Shopping", "Other"):
            assert category in body, (
                f"Category option '{category}' must still appear in the form after a validation error"
            )


# ================================================================== #
# DB isolation — user scoping                                         #
# ================================================================== #

class TestAddExpenseUserIsolation:

    def test_expense_belongs_to_correct_user_not_other_user(self, app, client):
        """Two users register; only the second user's expense must appear under their ID."""
        with app.app_context():
            uid1 = create_user("User One", "user1@test.com", generate_password_hash("pass1234"))
            uid2 = create_user("User Two", "user2@test.com", generate_password_hash("pass5678"))

        # Log in as user 2 and add an expense
        with client.session_transaction() as sess:
            sess["user_id"] = uid2
            sess["user_name"] = "User Two"

        client.post("/expenses/add", data={
            "amount": "200.00",
            "category": "Shopping",
            "date": "2026-06-10",
            "description": "User two exclusive expense",
        })

        with app.app_context():
            conn = get_db()
            # Must appear under uid2
            row2 = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ? AND description = ?",
                (uid2, "User two exclusive expense"),
            ).fetchone()
            # Must NOT appear under uid1
            row1 = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ? AND description = ?",
                (uid1, "User two exclusive expense"),
            ).fetchone()
            conn.close()

        assert row2 is not None, (
            "The expense must be stored under the logged-in user's user_id (uid2)"
        )
        assert row1 is None, (
            "The expense must not appear under a different user's user_id (uid1)"
        )

    def test_multiple_expenses_incrementally_added(self, auth_client, app):
        """Adding two expenses in sequence must produce exactly two rows for that user."""
        client, uid = auth_client
        for amount, desc in [("10.00", "First expense"), ("20.00", "Second expense")]:
            client.post("/expenses/add", data={
                "amount": amount,
                "category": "Other",
                "date": "2026-06-01",
                "description": desc,
            })
        with app.app_context():
            conn = get_db()
            rows = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ?", (uid,)
            ).fetchall()
            conn.close()
        assert len(rows) == 2, (
            "After two valid POSTs, the user must have exactly 2 expense rows in the DB"
        )
