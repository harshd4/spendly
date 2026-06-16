import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, session, redirect, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import (
    get_db,
    init_db,
    seed_db,
    create_user,
    get_user_by_email,
    insert_expense,
    get_expense_by_id,
    update_expense,
    remove_expense,
)
from database.queries import (
    get_user_by_id,
    get_summary_stats,
    get_recent_transactions,
    get_category_breakdown,
)


def _parse_date(val):
    if not val:
        return None
    try:
        datetime.strptime(val, "%Y-%m-%d")
        return val
    except ValueError:
        return None


def _validate_expense_form(amount_str, date_str, category, description):
    if len(description) > 500:
        return "Description must be 500 characters or fewer.", None
    try:
        amount = float(amount_str)
        if amount <= 0 or amount > 1_000_000:
            raise ValueError
    except (ValueError, TypeError):
        return "Amount must be between ₹0.01 and ₹10,00,000.", None
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return "Enter a valid date (YYYY-MM-DD).", None
    if category not in VALID_CATEGORIES:
        return "Select a valid category.", None
    return None, amount


VALID_CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]

app = Flask(__name__)
app.secret_key = (
    "dev-secret"  # TODO: replace with os.environ.get("SECRET_KEY") in production
)

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #


@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("landing"))
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm", "")

    if not name:
        return render_template(
            "register.html", error="Name is required.", name=name, email=email
        )
    if "@" not in email or "." not in email.split("@")[-1]:
        return render_template(
            "register.html",
            error="Enter a valid email address.",
            name=name,
            email=email,
        )
    if len(password) < 8:
        return render_template(
            "register.html",
            error="Password must be at least 8 characters.",
            name=name,
            email=email,
        )
    if password != confirm:
        return render_template(
            "register.html", error="Passwords do not match.", name=name, email=email
        )

    try:
        user_id = create_user(name, email, generate_password_hash(password))
    except sqlite3.IntegrityError:
        return render_template(
            "register.html",
            error="An account with that email already exists.",
            name=name,
            email=email,
        )
    except Exception:
        abort(500)

    session["user_id"] = user_id
    session["user_name"] = name
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template("login.html", error="Invalid email or password.")

    user = get_user_by_email(email)
    if user is None:
        return render_template("login.html", error="Invalid email or password.")

    if not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Invalid email or password.")

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #


@app.route("/dashboard")
def dashboard():
    return "Dashboard — coming soon"


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    uid = session["user_id"]
    user = get_user_by_id(uid)
    if user is None:
        abort(404)

    date_from = _parse_date(request.args.get("date_from"))
    date_to = _parse_date(request.args.get("date_to"))

    stats = get_summary_stats(uid, date_from=date_from, date_to=date_to)
    transactions = get_recent_transactions(uid, date_from=date_from, date_to=date_to)
    categories = get_category_breakdown(uid, date_from=date_from, date_to=date_to)

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        date_from=date_from,
        date_to=date_to,
    )


@app.route("/analytics")
def analytics():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template("analytics.html")


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    if request.method == "GET":
        return render_template("add_expense.html", categories=VALID_CATEGORIES)

    amount_str = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date_str = request.form.get("date", "").strip()
    description = request.form.get("description", "").strip()

    def redisplay(error):
        return render_template(
            "add_expense.html",
            categories=VALID_CATEGORIES,
            error=error,
            amount=amount_str,
            category=category,
            date=date_str,
            description=description,
        )

    error, amount = _validate_expense_form(amount_str, date_str, category, description)
    if error:
        return redisplay(error)

    insert_expense(session["user_id"], amount, category, date_str, description or None)
    return redirect(url_for("profile", success=1))


@app.route("/expenses/<int:expense_id>/edit", methods=["GET", "POST"])
def edit_expense(expense_id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    expense = get_expense_by_id(expense_id, session["user_id"])
    if expense is None:
        abort(404)

    if request.method == "GET":
        return render_template(
            "edit_expense.html", expense=expense, categories=VALID_CATEGORIES
        )

    amount_str = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date_str = request.form.get("date", "").strip()
    description = request.form.get("description", "").strip()

    def redisplay(error):
        return render_template(
            "edit_expense.html",
            expense=expense,
            categories=VALID_CATEGORIES,
            error=error,
            amount=amount_str,
            category=category,
            date=date_str,
            description=description,
        )

    error, amount = _validate_expense_form(amount_str, date_str, category, description)
    if error:
        return redisplay(error)

    rows_updated = update_expense(
        expense_id, session["user_id"], amount, category, date_str, description or None
    )
    if rows_updated == 0:
        abort(404)
    return redirect(url_for("profile", updated=1))


@app.route("/expenses/<int:expense_id>/delete", methods=["POST"])
def delete_expense(expense_id):
    if not session.get("user_id"):
        return redirect(url_for("login"))
    rows_deleted = remove_expense(expense_id, session["user_id"])
    if rows_deleted == 0:
        abort(404)
    return redirect(url_for("profile", deleted=1))


if __name__ == "__main__":
    app.run(debug=True, port=5001)
