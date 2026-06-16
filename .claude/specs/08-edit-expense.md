# Spec: Edit Expense

## Overview
This feature lets logged-in users edit an existing expense via a pre-filled form at `/expenses/<id>/edit`. It complements Step 07 (Add Expense) by closing the loop on data entry errors — users can correct a wrong amount, date, category, or description without deleting and re-adding the record. The route accepts a GET to render the pre-filled form and a POST to validate and update the row, then redirects to the profile page on success. Ownership is enforced: a user may only edit their own expenses.

## Depends on
- Step 01 — Database Setup (`expenses` table exists)
- Step 03 — Login and Logout (session-based auth guard)
- Step 04/05 — Profile Page (redirect target after success; transaction list needs Edit links)
- Step 07 — Add Expense (`insert_expense` helper, `add_expense.html` form as structural reference)

## Routes
- `GET /expenses/<int:id>/edit` — render the edit form pre-filled with the expense's current values — logged-in only
- `POST /expenses/<int:id>/edit` — validate and update the expense row, redirect to `/profile` — logged-in only

## Database changes
No new tables or columns. Two new helpers must be added to `database/db.py`:

- `get_expense_by_id(expense_id, user_id)` — fetches a single expense row by `id` AND `user_id` (ownership check built in); returns `None` if not found or not owned by the user
- `update_expense(expense_id, user_id, amount, category, date, description)` — issues an `UPDATE` scoped to both `id` and `user_id` so one user can never overwrite another's row

## Templates
- **Create:** `templates/edit_expense.html` — form identical in structure to `add_expense.html` but pre-filled with existing values; heading reads "Edit Expense"; submit button reads "Save Changes". Extends `base.html`.
- **Modify:** `templates/profile.html` — add an "Actions" column to the `tx-table` thead/tbody with an Edit link (`url_for('edit_expense', id=tx.id)`) per row. Requires `id` to be present in each `tx` dict (see Files to change below).

## Files to change
- `app.py` — replace the stub `edit_expense` route with a full GET/POST implementation; import `get_expense_by_id` and `update_expense` from `database.db`
- `database/db.py` — add `get_expense_by_id(expense_id, user_id)` and `update_expense(expense_id, user_id, amount, category, date, description)`
- `database/queries.py` — add `id` to the `SELECT` in `get_recent_transactions` so each transaction dict carries its row id for the Edit link
- `templates/profile.html` — add "Actions" `<th>` and a per-row `<td>` with an Edit link

## Files to create
- `templates/edit_expense.html` — the pre-filled edit form
- `static/css/edit_expense.css` — page-specific styles (can mirror `add_expense.css` structure)

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only
- Parameterised queries only — never f-strings in SQL
- Use `get_db()` from `database/db.py` for every connection
- All templates must extend `base.html`
- Use CSS variables — never hardcode hex values
- Auth guard: if `session.get("user_id")` is falsy, redirect to `/login`
- Ownership guard: `get_expense_by_id` must filter by both `id` and `user_id`; if the result is `None`, call `abort(404)`
- Valid categories are the same as Step 07: Food, Transport, Bills, Health, Entertainment, Shopping, Other
- `amount` must be a positive number (> 0 and ≤ 1,000,000); reject zero, negative, or out-of-range values
- `date` must be a valid `YYYY-MM-DD` string; use `datetime.strptime` to validate
- `description` is optional — store `None` if blank; max 500 characters
- On validation error, re-render the edit form with the error message and the submitted (not original) values preserved (sticky form)
- On success, redirect to `url_for("profile", success=1)`
- Do NOT implement the delete route (Step 09) as part of this step

## Definition of done
- [ ] Visiting `/expenses/<id>/edit` while logged out redirects to `/login`
- [ ] Visiting `/expenses/<id>/edit` for an expense that belongs to another user (or doesn't exist) returns 404
- [ ] Visiting `/expenses/<id>/edit` while logged in renders a form pre-filled with that expense's current amount, category, date, and description
- [ ] Submitting the form with valid data updates the row in the `expenses` table and redirects to `/profile`
- [ ] Submitting with a missing or zero amount shows a validation error and re-populates the other fields
- [ ] Submitting with an invalid date shows a validation error
- [ ] Submitting with an invalid category shows a validation error
- [ ] After a successful edit, the updated values appear in the profile page transaction list
- [ ] The profile page transaction table shows an Edit link for each row that navigates to the correct `/expenses/<id>/edit` URL
