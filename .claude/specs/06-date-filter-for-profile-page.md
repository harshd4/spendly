# Spec: Date Filter For Profile Page

## Overview
Step 6 adds a date-range filter to the profile page so users can narrow the
stats, transaction list, and category breakdown to a specific period. The
page currently shows all-time data regardless of when expenses occurred. This
step adds a filter bar with quick-select presets (This Week, This Month, This
Year, All Time) and a custom date range picker, all driven by `date_from` and
`date_to` query-string parameters. All three data concerns — stats, transactions,
and category breakdown — must respect the active filter. No new tables or
columns are required; the existing `expenses.date` column (TEXT, `YYYY-MM-DD`)
is the filter key.

## Depends on
- Step 1: Database setup (`expenses` table with `date` column exists)
- Step 2: Registration (user accounts must be creatable)
- Step 3: Login / Logout (`session["user_id"]` must be set)
- Step 4: Profile page UI (template with all four sections already exists)
- Step 5: Backend connection (`get_summary_stats`, `get_recent_transactions`,
  `get_category_breakdown` already exist in `database/queries.py`)

## Routes
- `GET /profile` — modified to accept optional `date_from` and `date_to`
  query-string parameters (`YYYY-MM-DD`). No new routes. Access: logged-in only.

## Database changes
No database changes. The `expenses.date` column (`TEXT`, `YYYY-MM-DD`) already
exists and is the filter key.

## Templates
- **Modify**: `templates/profile.html`
  - Add a filter bar between the user info card and the stats grid containing:
    1. Four preset buttons: "All Time", "This Week", "This Month", "This Year"
    2. A custom date range form with two `<input type="date">` fields
       (`date_from`, `date_to`) and a submit button
  - Each preset button must be an `<a>` tag linking to `/profile` with the
    correct `date_from`/`date_to` query params computed by vanilla JS on page
    load (so the correct date range is always relative to today)
  - The active preset (or "Custom" if a non-preset range is active) must have
    a visually distinct state via a CSS class (e.g. `filter-btn--active`)
  - The section title "Recent Transactions" must append the active period in
    parentheses, e.g. "Recent Transactions (Jun 2026)"
  - Remove the hard-coded `limit=10` cap on transactions when a date filter is
    active — show all matching rows

## Files to change
- `app.py`
  - Read `date_from` and `date_to` from `request.args`
  - Validate both values: if present they must match `YYYY-MM-DD`; invalid
    values should be silently ignored (fall back to `None`)
  - Pass `date_from` and `date_to` as keyword arguments to all three query
    helpers
  - Pass `date_from` and `date_to` back to the template as context variables
    so the filter bar can reflect the active selection
- `database/queries.py`
  - `get_summary_stats(user_id, date_from=None, date_to=None)` — add `WHERE`
    clauses filtering `expenses.date >= date_from` and/or `<= date_to` when
    those values are not `None`. Use parameterised queries only.
  - `get_recent_transactions(user_id, limit=10, date_from=None, date_to=None)`
    — same date-range `WHERE` clauses; when either date param is provided,
    ignore the `limit` (show all matching rows for the period)
  - `get_category_breakdown(user_id, date_from=None, date_to=None)` — same
    date-range `WHERE` clauses

## Files to create
- `static/css/profile-filter.css` — styles for the filter bar only (preset
  buttons, active state, custom range inputs). Import via a `<link>` tag in
  `profile.html`'s `{% block head %}`. Use CSS variables for all colours.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only via `get_db()`
- Parameterised queries only — never string-format values into SQL
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline `<style>` tags
- Date validation in `app.py` must use `datetime.strptime(val, "%Y-%m-%d")`
  inside a try/except; on failure set the parameter to `None`
- Preset date ranges must be computed in vanilla JS using `new Date()` so they
  are always relative to today — do not hardcode specific dates in the template
- "This Week" is Monday–today (ISO week); "This Month" is first of the current
  calendar month–today; "This Year" is January 1st of the current year–today
- When both `date_from` and `date_to` are `None` the page behaves exactly as
  before Step 6 (all-time view) — no regressions
- The custom date range form must use `method="GET"` and `action="{{ url_for('profile') }}"`
- Do not remove the existing `limit=10` default for the no-filter case — only
  bypass the limit when a date filter is active

## Definition of done
- [ ] Visiting `/profile` with no query params shows all-time data (existing behaviour unchanged)
- [ ] Clicking "This Month" links to `/profile?date_from=YYYY-MM-01&date_to=YYYY-MM-DD` (today's date) and filters all three sections
- [ ] Clicking "This Week" links to `/profile?date_from=<monday>&date_to=<today>` and filters correctly
- [ ] Clicking "This Year" links to `/profile?date_from=YYYY-01-01&date_to=YYYY-MM-DD` and filters correctly
- [ ] Clicking "All Time" links to `/profile` (no params) and shows all expenses
- [ ] Submitting the custom date range form updates all stats, transactions, and category breakdown
- [ ] The active preset button has the `filter-btn--active` CSS class applied
- [ ] The transaction section title shows the active date range in parentheses
- [ ] A date range with no matching expenses shows ₹0.00 total spent, 0 transactions, and an empty category breakdown — no errors
- [ ] Passing an invalid `date_from` or `date_to` value (e.g. `?date_from=abc`) falls back to the all-time view without a 500 error
- [ ] No hex colour values appear in `profile-filter.css` — only CSS variables
