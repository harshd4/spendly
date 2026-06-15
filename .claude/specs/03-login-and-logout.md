# Spec: Login and Logout

## Overview
Implement login and logout so registered users can authenticate into Spendly and safely end their session. The login route validates credentials against the stored password hash, sets the session, and redirects to the dashboard. The logout route clears the session and redirects to the landing page. This step also makes the navbar session-aware so it shows contextually correct links — sign-in/register for guests, logout for authenticated users.

## Depends on
- Step 01 — Database Setup (`get_db()`, `users` table must exist)
- Step 02 — Registration (`create_user()`, session keys `user_id` / `user_name` convention established)

## Routes
- `POST /login` — validate email + password, set session, redirect to `/dashboard` — public
- `GET /logout` — clear session, redirect to `/` — logged-in (no hard guard needed at this step)

## Database changes
No new tables or columns.

One new helper must be added to `database/db.py`:
- `get_user_by_email(email)` — fetches a single row from `users` by email; returns a `sqlite3.Row` or `None`

## Templates
- **Modify:** `templates/login.html` — fix hardcoded `action="/login"` to `action="{{ url_for('login') }}"`
- **Modify:** `templates/base.html` — make nav links session-aware: show "Sign in" + "Get started" when `session.user_id` is absent; show "Sign out" linking to `url_for('logout')` when the user is logged in; also fix the two hardcoded footer URLs (`/terms`, `/privacy`) to use `url_for()`

## Files to change
- `app.py` — add `POST` to the `/login` route's `methods`; implement login logic; implement `GET /logout`; import `check_password_hash` from `werkzeug.security`
- `database/db.py` — add `get_user_by_email(email)` helper
- `templates/login.html` — replace hardcoded `action="/login"` with `url_for('login')`
- `templates/base.html` — conditionally render nav links based on `session`; fix hardcoded footer URLs

## Files to create
None.

## New dependencies
No new pip packages.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only
- Parameterised queries only — never f-strings in SQL
- Passwords verified with `werkzeug.security.check_password_hash` — never compare plaintext
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- On invalid credentials (wrong email or wrong password) re-render `login.html` with a generic error message such as "Invalid email or password." — do not reveal which field was wrong
- On successful login store `session["user_id"]` and `session["user_name"]` then redirect to `url_for("dashboard")`
- `GET /logout` must call `session.clear()` (not manual key deletion) then redirect to `url_for("landing")`
- In `base.html` check `session.get("user_id")` (not `session["user_id"]`) to avoid `KeyError` on unauthenticated requests
- Use `url_for()` for every internal link — no hardcoded paths anywhere

## Definition of done
- [ ] Submitting the login form with a valid email and correct password sets `session["user_id"]` and `session["user_name"]` and redirects to `/dashboard`
- [ ] Submitting with an unrecognised email re-renders the login form with a generic error; no crash
- [ ] Submitting with a correct email but wrong password re-renders the login form with the same generic error; no crash
- [ ] Visiting `/logout` clears the session and redirects to the landing page (`/`)
- [ ] After logout, visiting `/logout` again (or pressing Back) does not restore the session
- [ ] The navbar shows "Sign in" and "Get started" for unauthenticated visitors
- [ ] The navbar shows "Sign out" (linking to `/logout`) for a logged-in user
- [ ] The login form `action` attribute uses `url_for('login')`, not a hardcoded path
- [ ] Footer links use `url_for('terms')` and `url_for('privacy')`, not hardcoded paths
