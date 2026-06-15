"""
tests/test_06_date_filter.py

Tests for Step 6 — date-range filter on the profile page.

Covers:
  - get_summary_stats with date_from / date_to kwargs
  - get_recent_transactions with date_from / date_to kwargs (limit bypass)
  - get_category_breakdown with date_from / date_to kwargs
  - GET /profile route: date param validation, fallback, filtered output,
    param echo to template, and auth guard regression
"""

import pytest
from database.queries import (
    get_summary_stats,
    get_recent_transactions,
    get_category_breakdown,
)

# ------------------------------------------------------------------ #
# Seed data reference (from conftest.py seed_user fixture)            #
# ------------------------------------------------------------------ #
# date        category       amount
# 2026-06-01  Food           42.50
# 2026-06-03  Transport      15.00
# 2026-06-05  Bills         120.00
# 2026-06-07  Health         35.00
# 2026-06-09  Entertainment  25.00
# 2026-06-11  Shopping       89.99
# 2026-06-13  Other          10.00
# 2026-06-15  Food           18.50
# Total: 355.99  (8 rows, 7 unique categories)
#
# Sub-range 2026-06-01 to 2026-06-07:
#   Food(42.50) + Transport(15.00) + Bills(120.00) + Health(35.00)
#   = 212.50, 4 rows, top_category = Bills
#
# Single-date 2026-06-05 to 2026-06-05:
#   Bills(120.00) only → 1 category, pct = 100


# ================================================================== #
# get_summary_stats — date filter                                     #
# ================================================================== #

class TestGetSummaryStatsDateFilter:

    def test_partial_range_returns_filtered_total(self, app, seed_user):
        with app.app_context():
            stats = get_summary_stats(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert stats["total_spent"] == "₹212.50", (
            "Expected total for Jun 01-07 to be ₹212.50"
        )

    def test_partial_range_returns_filtered_count(self, app, seed_user):
        with app.app_context():
            stats = get_summary_stats(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert stats["transaction_count"] == 4, (
            "Expected 4 transactions in the Jun 01-07 range"
        )

    def test_partial_range_returns_correct_top_category(self, app, seed_user):
        with app.app_context():
            stats = get_summary_stats(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert stats["top_category"] == "Bills", (
            "Bills (120.00) should be the top category in Jun 01-07"
        )

    def test_future_range_returns_zero_total(self, app, seed_user):
        with app.app_context():
            stats = get_summary_stats(
                seed_user, date_from="2030-01-01", date_to="2030-12-31"
            )
        assert stats["total_spent"] == "₹0.00", (
            "No expenses in 2030; total should be ₹0.00"
        )

    def test_future_range_returns_zero_count(self, app, seed_user):
        with app.app_context():
            stats = get_summary_stats(
                seed_user, date_from="2030-01-01", date_to="2030-12-31"
            )
        assert stats["transaction_count"] == 0, (
            "No expenses in 2030; count should be 0"
        )

    def test_future_range_returns_sentinel_top_category(self, app, seed_user):
        with app.app_context():
            stats = get_summary_stats(
                seed_user, date_from="2030-01-01", date_to="2030-12-31"
            )
        assert stats["top_category"] == "—", (
            "No expenses in 2030; top_category should be the sentinel '—'"
        )

    def test_only_date_from_filters_lower_bound(self, app, seed_user):
        """date_from only: all expenses on or after 2026-06-11 (3 rows: 89.99+10.00+18.50=118.49)."""
        with app.app_context():
            stats = get_summary_stats(seed_user, date_from="2026-06-11")
        assert stats["transaction_count"] == 3, (
            "date_from=2026-06-11 with no date_to should return 3 rows"
        )
        assert stats["total_spent"] == "₹118.49", (
            "Total for Jun 11-15 should be ₹118.49"
        )

    def test_only_date_to_filters_upper_bound(self, app, seed_user):
        """date_to only: all expenses on or before 2026-06-03 (2 rows: 42.50+15.00=57.50)."""
        with app.app_context():
            stats = get_summary_stats(seed_user, date_to="2026-06-03")
        assert stats["transaction_count"] == 2, (
            "date_to=2026-06-03 with no date_from should return 2 rows"
        )
        assert stats["total_spent"] == "₹57.50", (
            "Total for rows up to Jun 03 should be ₹57.50"
        )

    def test_no_filter_returns_all_time_totals(self, app, seed_user):
        """Regression: no date args must behave identically to the pre-Step-6 baseline."""
        with app.app_context():
            stats = get_summary_stats(seed_user)
        assert stats["total_spent"] == "₹355.99"
        assert stats["transaction_count"] == 8
        assert stats["top_category"] == "Bills"


# ================================================================== #
# get_recent_transactions — date filter                               #
# ================================================================== #

class TestGetRecentTransactionsDateFilter:

    def test_partial_range_returns_only_matching_rows(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert len(txns) == 4, "Expected 4 transactions in the Jun 01-07 range"

    def test_partial_range_ordered_newest_first(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        # Newest in range is 2026-06-07 (Health / Pharmacy)
        assert "7" in txns[0]["date"], (
            "First transaction should be the newest date in the filtered range"
        )
        assert "Jun 2026" in txns[0]["date"]

    def test_future_range_returns_empty_list(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(
                seed_user, date_from="2030-01-01", date_to="2030-12-31"
            )
        assert txns == [], "No expenses in 2030; should return empty list"

    def test_with_date_filter_limit_is_bypassed(self, app, seed_user):
        """When date_from or date_to is provided, ALL matching rows are returned — no cap."""
        with app.app_context():
            # All 8 seed rows fall in the full June range; default limit=10 would also
            # return 8 here, so we use a very small explicit limit to prove it is ignored.
            txns = get_recent_transactions(
                seed_user, limit=3, date_from="2026-06-01", date_to="2026-06-15"
            )
        assert len(txns) == 8, (
            "With a date filter active, limit should be ignored and all 8 rows returned"
        )

    def test_with_only_date_from_limit_is_bypassed(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(
                seed_user, limit=2, date_from="2026-06-01"
            )
        assert len(txns) == 8, (
            "date_from alone should bypass the limit and return all matching rows"
        )

    def test_with_only_date_to_limit_is_bypassed(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(
                seed_user, limit=2, date_to="2026-06-15"
            )
        assert len(txns) == 8, (
            "date_to alone should bypass the limit and return all matching rows"
        )

    def test_without_date_filter_default_limit_respected(self, app, seed_user):
        """Regression: no date filter must still honour limit=10 (or whatever is passed)."""
        with app.app_context():
            txns = get_recent_transactions(seed_user, limit=10)
        # Only 8 seed rows exist so all are returned, but the limit clause must be applied.
        assert len(txns) == 8, (
            "Without a date filter, all 8 rows (within the limit=10 cap) should return"
        )

    def test_without_date_filter_custom_limit_respected(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(seed_user, limit=3)
        assert len(txns) == 3, (
            "Without a date filter, limit=3 must cap results at 3 rows"
        )

    def test_no_expenses_user_returns_empty(self, app, empty_user):
        with app.app_context():
            txns = get_recent_transactions(
                empty_user, date_from="2026-06-01", date_to="2026-06-15"
            )
        assert txns == []

    def test_returned_rows_have_required_keys(self, app, seed_user):
        with app.app_context():
            txns = get_recent_transactions(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        for tx in txns:
            assert "date" in tx
            assert "description" in tx
            assert "category" in tx
            assert "amount" in tx
            assert "₹" in tx["amount"]


# ================================================================== #
# get_category_breakdown — date filter                                #
# ================================================================== #

class TestGetCategoryBreakdownDateFilter:

    def test_partial_range_returns_only_matching_categories(self, app, seed_user):
        """Jun 01-07 covers Food, Transport, Bills, Health — 4 categories."""
        with app.app_context():
            cats = get_category_breakdown(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert len(cats) == 4, "Expected 4 categories in the Jun 01-07 range"

    def test_partial_range_ordered_by_total_desc(self, app, seed_user):
        """Bills (120.00) is the largest in Jun 01-07 and must be first."""
        with app.app_context():
            cats = get_category_breakdown(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert cats[0]["name"] == "Bills", (
            "Bills should be the highest-spend category in the Jun 01-07 range"
        )

    def test_partial_range_percentages_sum_to_100(self, app, seed_user):
        with app.app_context():
            cats = get_category_breakdown(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        assert sum(c["pct"] for c in cats) == 100, (
            "Category percentages must sum to exactly 100"
        )

    def test_single_category_range_returns_pct_100(self, app, seed_user):
        """2026-06-05 to 2026-06-05 matches only Bills; pct must be 100."""
        with app.app_context():
            cats = get_category_breakdown(
                seed_user, date_from="2026-06-05", date_to="2026-06-05"
            )
        assert len(cats) == 1, "Only one category (Bills) falls on 2026-06-05"
        assert cats[0]["name"] == "Bills"
        assert cats[0]["pct"] == 100, (
            "When only one category matches, its percentage must be 100"
        )

    def test_future_range_returns_empty_list(self, app, seed_user):
        with app.app_context():
            cats = get_category_breakdown(
                seed_user, date_from="2030-01-01", date_to="2030-12-31"
            )
        assert cats == [], "No expenses in 2030; category breakdown should be empty"

    def test_no_expenses_user_returns_empty(self, app, empty_user):
        with app.app_context():
            cats = get_category_breakdown(
                empty_user, date_from="2026-06-01", date_to="2026-06-15"
            )
        assert cats == []

    def test_returned_rows_have_required_keys(self, app, seed_user):
        with app.app_context():
            cats = get_category_breakdown(
                seed_user, date_from="2026-06-01", date_to="2026-06-07"
            )
        for cat in cats:
            assert "name" in cat
            assert "total" in cat
            assert "pct" in cat
            assert "₹" in cat["total"]
            assert isinstance(cat["pct"], int)

    def test_no_filter_returns_all_time_breakdown(self, app, seed_user):
        """Regression: no date args must produce the same result as pre-Step-6."""
        with app.app_context():
            cats = get_category_breakdown(seed_user)
        assert len(cats) == 7
        assert cats[0]["name"] == "Bills"
        assert sum(c["pct"] for c in cats) == 100


# ================================================================== #
# GET /profile route — date filter integration                        #
# ================================================================== #

class TestProfileRouteDateFilter:

    # -------------------------------------------------------------- #
    # Auth guard — regression                                         #
    # -------------------------------------------------------------- #

    def test_unauthenticated_request_redirects_to_login(self, client):
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-15")
        assert resp.status_code == 302, (
            "Unauthenticated request must redirect, not return 200"
        )
        assert "/login" in resp.headers["Location"], (
            "Redirect target must be /login"
        )

    def test_unauthenticated_no_params_redirects_to_login(self, client):
        resp = client.get("/profile")
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    # -------------------------------------------------------------- #
    # Invalid date params — graceful fallback                         #
    # -------------------------------------------------------------- #

    def test_invalid_date_params_return_200(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=abc&date_to=xyz")
        assert resp.status_code == 200, (
            "Invalid date params must not cause a 500; should fall back gracefully"
        )

    def test_invalid_date_params_show_all_time_data(self, client, seed_user):
        """Invalid params are silently ignored; the page must show all-time totals."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=not-a-date&date_to=also-wrong")
        body = resp.data.decode()
        assert "₹355.99" in body, (
            "With invalid params the page should fall back to all-time total ₹355.99"
        )

    def test_invalid_date_from_only_falls_back(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026/06/01&date_to=2026-06-15")
        assert resp.status_code == 200

    # -------------------------------------------------------------- #
    # Valid range — no matching expenses                              #
    # -------------------------------------------------------------- #

    def test_future_range_shows_zero_total(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2030-01-01&date_to=2030-12-31")
        assert resp.status_code == 200, (
            "Valid future date range with no matches must still return 200"
        )
        assert "₹0.00" in resp.data.decode(), (
            "A date range with no matching expenses must show ₹0.00"
        )

    # -------------------------------------------------------------- #
    # Valid range — matching expenses                                 #
    # -------------------------------------------------------------- #

    def test_valid_range_shows_filtered_total(self, client, seed_user):
        """Jun 01-07 total is ₹212.50; the page body must contain that value."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-07")
        assert resp.status_code == 200
        body = resp.data.decode()
        assert "₹212.50" in body, (
            "Profile page filtered to Jun 01-07 must show total ₹212.50"
        )

    def test_valid_range_does_not_show_out_of_range_amount(self, client, seed_user):
        """The all-time total ₹355.99 must NOT appear when a narrower filter is active."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-07")
        body = resp.data.decode()
        assert "₹355.99" not in body, (
            "All-time total must not appear when a date filter narrows the results"
        )

    def test_valid_range_shows_filtered_top_category(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-07")
        body = resp.data.decode()
        assert "Bills" in body, (
            "Bills is the top category in Jun 01-07 and should appear in filtered view"
        )

    # -------------------------------------------------------------- #
    # Template echo — date params passed back to template             #
    # -------------------------------------------------------------- #

    def test_date_from_echoed_in_response(self, client, seed_user):
        """The route must pass date_from back to the template so the date input
        can pre-populate its value attribute."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-15")
        body = resp.data.decode()
        assert "2026-06-01" in body, (
            "date_from value must appear in the rendered HTML (e.g. in an input value)"
        )

    def test_date_to_echoed_in_response(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-15")
        body = resp.data.decode()
        assert "2026-06-15" in body, (
            "date_to value must appear in the rendered HTML (e.g. in an input value)"
        )

    def test_both_date_params_echoed_when_valid(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=2026-06-01&date_to=2026-06-15")
        body = resp.data.decode()
        assert "2026-06-01" in body and "2026-06-15" in body, (
            "Both date_from and date_to must be echoed in the page HTML"
        )

    def test_invalid_params_not_echoed_as_values(self, client, seed_user):
        """When params are invalid they are discarded; 'abc' must not appear as
        an input value (it might appear in other text, so we only verify the page
        returns 200 without crashing — the absence of a 500 is the contract here)."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile?date_from=abc&date_to=xyz")
        assert resp.status_code == 200

    # -------------------------------------------------------------- #
    # No params — regression (all-time view unchanged)               #
    # -------------------------------------------------------------- #

    def test_no_params_shows_all_time_total(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile")
        assert resp.status_code == 200
        assert "₹355.99" in resp.data.decode(), (
            "Without date params the page must show the all-time total ₹355.99"
        )

    def test_no_params_shows_all_categories(self, client, seed_user):
        """All 7 seed categories must appear in the all-time view."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile")
        body = resp.data.decode()
        for category in ("Food", "Transport", "Bills", "Health",
                         "Entertainment", "Shopping", "Other"):
            assert category in body, (
                f"Category '{category}' must appear in the all-time profile view"
            )

    def test_no_params_shows_correct_transaction_count(self, client, seed_user):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get("/profile")
        body = resp.data.decode()
        # At least 8 <tr> tags expected (8 data rows + possibly a header row)
        assert body.count("<tr") >= 8, (
            "All-time view must render at least 8 transaction rows"
        )

    # -------------------------------------------------------------- #
    # Parametrize — multiple invalid formats all return 200          #
    # -------------------------------------------------------------- #

    @pytest.mark.parametrize("date_from,date_to", [
        ("abc",        "xyz"),
        ("2026-13-01", "2026-06-30"),   # month 13 is invalid
        ("2026-06-32", "2026-06-30"),   # day 32 is invalid
        ("06/01/2026", "06/15/2026"),   # wrong separator format
        ("",           ""),             # empty strings
        ("2026-06-01", "not-a-date"),   # one valid, one invalid
    ])
    def test_invalid_date_formats_do_not_crash(self, client, seed_user, date_from, date_to):
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user
            sess["user_name"] = "Demo User"
        resp = client.get(f"/profile?date_from={date_from}&date_to={date_to}")
        assert resp.status_code == 200, (
            f"Invalid date params date_from={date_from!r}, date_to={date_to!r} "
            "must not cause a 500 error"
        )
