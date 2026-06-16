# Spec: Delete Expense

## Overview
This step implements the ability for a logged-in user to delete one of their own
expenses. A delete button is added to each row in the profile page's transaction
table. The deletion is submitted as a POST request (using a small inline form) to
prevent accidental deletions via link prefetching or browser history replay. The
route verifies ownership before deleting, then redirects back to the profile page
with a confirmation banner.

## Depends on
- Step 01 — Database setup (users and expenses tables)
- Step 04 — Profile page (transactions table where the delete button lives)
- Step 07 — Add Expense (insert_expense, get_expense_by_id already exist in db.py)
- Step 08 — Edit Expense (update_expense pattern; same ownership-check idiom)

## Routes
- `POST /expenses/<int:expense_id>/delete` — delete the expense with the given id,
  but only if it belongs to the current user — logged-in only

> The existing stub uses `GET` and the parameter name `id`. This step replaces
> it: change the method to `POST` and rename the URL parameter to `expense_id`
> for consistency with `edit_expense`.

## Database changes
No new tables or columns. One new helper function:

```python
def delete_expense(expense_id: int, user_id: int) -> int:
    """Delete expense owned by user_id. Returns rowcount (0 = not found/not owner)."""
```

## Templates
- **Modify:** `templates/profile.html`
  - In each `<tr>` in the transaction table, add a delete `<form>` next to the
    existing Edit link inside the Actions `<td>`.
  - Add a `deleted` success banner (same style as the existing `success` and
    `updated` banners) just below the existing banners.

## Files to change
- `app.py` — replace the stub `delete_expense` route with the real implementation
- `database/db.py` — add `delete_expense(expense_id, user_id)` helper
- `templates/profile.html` — add delete form to each transaction row and the
  deleted banner

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — use raw `sqlite3` with `get_db()`
- Parameterised queries only — `DELETE FROM expenses WHERE id = ? AND user_id = ?`
- The route must be `POST` only — no `GET` handler for deletion
- Verify ownership inside the DB helper by including `user_id` in the WHERE clause;
  if `rowcount == 0`, the route must `abort(404)`
- Import `delete_expense` from `database.db` at the top of `app.py` (alongside the
  other imports)
- The inline delete form in `profile.html` must use `method="POST"` and
  `action="{{ url_for('delete_expense', expense_id=tx.id) }}"`
- Add a small JavaScript `confirm()` call on the form's `submit` event so the user
  is warned before the delete goes through — vanilla JS only, no frameworks
- All templates extend `base.html`
- Use CSS variables — never hardcode hex values
- Redirect to `url_for('profile', deleted=1)` after a successful delete

## Definition of done
- [ ] Visiting `POST /expenses/<id>/delete` with a valid expense id belonging to the
      current user removes that expense and redirects to `/profile?deleted=1`
- [ ] The profile page shows "Expense deleted successfully." when `?deleted=1` is
      present in the URL
- [ ] After deletion the deleted expense no longer appears in the transactions table
- [ ] Attempting to delete an expense that belongs to a different user returns 404
- [ ] Attempting to delete a non-existent expense returns 404
- [ ] The delete button appears in every row of the transactions table on the
      profile page
- [ ] Clicking the delete button shows a browser confirm dialog before submitting
- [ ] Cancelling the confirm dialog does NOT submit the form or delete the expense
- [ ] The existing Edit link in each row is unaffected
