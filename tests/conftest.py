import pytest
from werkzeug.security import generate_password_hash
import database.db as db_module
from app import app as flask_app
from database.db import init_db, create_user, get_db


@pytest.fixture
def app(tmp_path):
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
def seed_user(app):
    with app.app_context():
        uid = create_user(
            "Demo User", "demo@spendly.com", generate_password_hash("demo123")
        )
        conn = get_db()
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            [
                (uid, 42.50,  "Food",          "2026-06-01", "Groceries"),
                (uid, 15.00,  "Transport",     "2026-06-03", "Bus pass top-up"),
                (uid, 120.00, "Bills",         "2026-06-05", "Electricity bill"),
                (uid, 35.00,  "Health",        "2026-06-07", "Pharmacy"),
                (uid, 25.00,  "Entertainment", "2026-06-09", "Movie tickets"),
                (uid, 89.99,  "Shopping",      "2026-06-11", "New shoes"),
                (uid, 10.00,  "Other",         "2026-06-13", "Miscellaneous"),
                (uid, 18.50,  "Food",          "2026-06-15", "Lunch out"),
            ],
        )
        conn.commit()
        conn.close()
    return uid


@pytest.fixture
def empty_user(app):
    with app.app_context():
        return create_user(
            "Empty User", "empty@test.com", generate_password_hash("pass1234")
        )
