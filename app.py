import sqlite3
from flask import Flask, render_template, request, session, redirect, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db, init_db, seed_db, create_user, get_user_by_email

app = Flask(__name__)
app.secret_key = "dev-secret"  # TODO: replace with os.environ.get("SECRET_KEY") in production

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

    name     = request.form.get("name",     "").strip()
    email    = request.form.get("email",    "").strip()
    password = request.form.get("password", "")
    confirm  = request.form.get("confirm",  "")

    if not name:
        return render_template("register.html", error="Name is required.", name=name, email=email)
    if "@" not in email or "." not in email.split("@")[-1]:
        return render_template("register.html", error="Enter a valid email address.", name=name, email=email)
    if len(password) < 8:
        return render_template("register.html", error="Password must be at least 8 characters.", name=name, email=email)
    if password != confirm:
        return render_template("register.html", error="Passwords do not match.", name=name, email=email)

    try:
        user_id = create_user(name, email, generate_password_hash(password))
    except sqlite3.IntegrityError:
        return render_template("register.html", error="An account with that email already exists.", name=name, email=email)
    except Exception:
        abort(500)

    session["user_id"]   = user_id
    session["user_name"] = name
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    if request.method == "GET":
        return render_template("login.html")

    email    = request.form.get("email",    "").strip()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template("login.html", error="Invalid email or password.")

    user = get_user_by_email(email)
    if user is None:
        return render_template("login.html", error="Invalid email or password.")

    if not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Invalid email or password.")

    session["user_id"]   = user["id"]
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

    user = {
        "name": "Priya Sharma",
        "email": "priya@example.com",
        "member_since": "January 2026",
    }

    stats = {
        "total_spent": "₹3,55,980",
        "transaction_count": 8,
        "top_category": "Bills",
    }

    transactions = [
        {"date": "15 Jun 2026", "description": "Lunch out",        "category": "Food",          "amount": "₹18.50"},
        {"date": "13 Jun 2026", "description": "Miscellaneous",     "category": "Other",         "amount": "₹10.00"},
        {"date": "11 Jun 2026", "description": "New shoes",         "category": "Shopping",      "amount": "₹89.99"},
        {"date": "09 Jun 2026", "description": "Movie tickets",     "category": "Entertainment", "amount": "₹25.00"},
        {"date": "07 Jun 2026", "description": "Pharmacy",          "category": "Health",        "amount": "₹35.00"},
        {"date": "05 Jun 2026", "description": "Electricity bill",  "category": "Bills",         "amount": "₹120.00"},
        {"date": "03 Jun 2026", "description": "Bus pass top-up",   "category": "Transport",     "amount": "₹15.00"},
        {"date": "01 Jun 2026", "description": "Groceries",         "category": "Food",          "amount": "₹42.50"},
    ]

    categories = [
        {"name": "Bills",         "total": "₹120.00", "pct": 100},
        {"name": "Shopping",      "total": "₹89.99",  "pct": 75},
        {"name": "Food",          "total": "₹61.00",  "pct": 51},
        {"name": "Health",        "total": "₹35.00",  "pct": 29},
        {"name": "Entertainment", "total": "₹25.00",  "pct": 21},
        {"name": "Transport",     "total": "₹15.00",  "pct": 13},
        {"name": "Other",         "total": "₹10.00",  "pct": 8},
    ]

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
