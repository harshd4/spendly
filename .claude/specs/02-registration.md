# Spec: Registration

## Overview
Implement user registration so new visitors can create a Spendly account. This step adds a `POST /register` handler that validates form input, hashes the password, inserts the user into `users`, starts a session, and redirects to the dashboard. It also wires up Flask's session secret key and flash messaging so errors surface cleanly to the user.

## Depends on
- Step 01 — Database Setup (`get_db()`, `init_db()`, `users` table must exist)

## Routes
- `POST /register` — validate and insert new user, set session, redirect to `/dashboard` — public

## Database changes
No new tables or columns. The existing `users` table (id, name, email, password_hash, created_at) is sufficient.

A new helper must be added to `database/db.py`:
- `create_user(name, email, password_hash)` — inserts a row and returns the new user id

## Templates
- **Modify:** `templates/register.html` — add `<form method="POST">` with fields for name, email, password, confirm password; display flashed error messages

## Files to change
- `app.py` — add `POST /register` route; set `app.secret_key`; import `session`, `flash`, `redirect`, `url_for`, `request` from flask
- `database/db.py` — add `create_user(name, email, password_hash)` helper
- `templates/register.html` — add form markup and flash error display

## Files to create
None.

## New dependencies
No new pip packages.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only
- Parameterised queries only — never f-strings in SQL
- Passwords hashed with `werkzeug.security.generate_password_hash` before storing
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- `app.secret_key` must be set before any session/flash usage — use a hard-coded dev string (e.g. `"dev-secret"`) for now; flag that it must be env-var-driven in production
- Catch `sqlite3.IntegrityError` for duplicate email — flash a user-facing message, re-render the form (do not crash)
- Validate server-side: name non-empty, valid email format (basic check), password ≥ 8 chars, passwords match
- After successful registration, store `session["user_id"]` and `session["user_name"]` then redirect to `/dashboard` (the stub route — it can remain a stub; just redirect there)
- Use `abort()` for unexpected server errors, not bare string returns

## Definition of done
- [ ] Submitting the form with valid data creates a new row in `users` with a hashed password
- [ ] The new user is immediately logged in (session contains `user_id` and `user_name`)
- [ ] User is redirected to `/dashboard` after successful registration
- [ ] Submitting a duplicate email flashes an error and re-renders the form — no duplicate row inserted
- [ ] Submitting mismatched passwords flashes an error and re-renders the form
- [ ] Submitting a password shorter than 8 characters flashes an error and re-renders the form
- [ ] Submitting with an empty name flashes an error and re-renders the form
- [ ] Previously entered name and email are preserved in the form on validation failure (password is cleared)
- [ ] All form input reaches the route via `request.form` — no URL params
