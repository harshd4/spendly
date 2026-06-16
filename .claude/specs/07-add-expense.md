# Spec: Add Expense

## Overview
This feature lets logged-in users submit a new expense through a form at `/expenses/add`. It is the first write operation on the `expenses` table, turning the app from a read-only dashboard into an actual tracker. The route accepts a GET to render the form and a POST to validate and persist the entry, then redirects to the profile page on success.

## Depends on
- Step 01 — Database Setup (expenses table exists)
- Step 03 — Login and Logout (session-based auth guard)
- Step 04/05 — Profile Page (redirect target after success)

## Routes
- `GET /expenses/add` — render the add-expense form — logged-in only
- `POST /expenses/add` — validate and insert the expense, redirect to `/profile` — logged-in only

## Database changes
No new tables. The `expenses` table already exists:
```
expenses(id, user_id, amount, category, date, description, created_at)
```
A new DB helper `add_expense(user_id, amount, category, date, description)` must be added to `database/db.py`.

## Templates
- **Create:** `templates/add_expense.html` — form with fields: amount (number), category (select), date (date), description (text, optional). Extends `base.html`.
- **Modify:** none

## Files to change
- `app.py` — replace stub `add_expense` route with full GET/POST implementation; import `add_expense` from `database.db`
- `database/db.py` — add `add_expense(user_id, amount, category, date, description)` helper

## Files to create
- `templates/add_expense.html` — the expense form template
- `static/css/add_expense.css` — page-specific styles for the form

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only
- Parameterised queries only — never f-strings in SQL
- Use `get_db()` from `database/db.py` for every connection
- All templates must extend `base.html`
- Use CSS variables — never hardcode hex values
- Auth guard: if `session.get("user_id")` is falsy, redirect to `/login`
- Valid categories (hardcode this list in both the template and validation): Food, Transport, Bills, Health, Entertainment, Shopping, Other
- `amount` must be a positive number (> 0); reject zero or negative values
- `date` must be a valid `YYYY-MM-DD` string; use `datetime.strptime` to validate
- `description` is optional — store `None` if blank
- On validation error, re-render the form with the error message and previously entered values preserved (sticky form)
- On success, redirect to `url_for("profile")` with a flash-style query param or session message (keep it simple — a `success=1` query param on the redirect is acceptable)

## Definition of done
- [ ] Visiting `/expenses/add` while logged out redirects to `/login`
- [ ] Visiting `/expenses/add` while logged in renders a form with amount, category (dropdown), date, and description fields
- [ ] Submitting the form with valid data inserts a row into the `expenses` table and redirects to `/profile`
- [ ] Submitting with a missing or zero amount shows a validation error and re-populates the other fields
- [ ] Submitting with an invalid date string shows a validation error
- [ ] Submitting with an invalid category shows a validation error
- [ ] After a successful add, the new expense appears in the profile page transaction list
