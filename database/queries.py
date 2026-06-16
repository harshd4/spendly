from datetime import datetime
from database.db import get_db


def get_user_by_id(user_id):
    conn = get_db()
    row = conn.execute(
        "SELECT name, email, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return None
    created = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S")
    return {
        "name": row["name"],
        "email": row["email"],
        "member_since": created.strftime("%B %Y"),
    }


def get_summary_stats(user_id, date_from=None, date_to=None):
    clauses = ["user_id = ?"]
    params = [user_id]
    if date_from:
        clauses.append("date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("date <= ?")
        params.append(date_to)
    where = " AND ".join(clauses)

    conn = get_db()
    row = conn.execute(
        "SELECT SUM(amount) AS total, COUNT(*) AS cnt FROM expenses WHERE " + where,
        tuple(params),
    ).fetchone()
    total = row["total"] or 0.0
    count = row["cnt"] or 0

    top = conn.execute(
        "SELECT category FROM expenses WHERE "
        + where
        + " GROUP BY category ORDER BY SUM(amount) DESC LIMIT 1",
        tuple(params),
    ).fetchone()
    conn.close()

    return {
        "total_spent": f"₹{total:,.2f}",
        "transaction_count": count,
        "top_category": top["category"] if top else "—",
    }


def get_recent_transactions(user_id, limit=10, date_from=None, date_to=None):
    clauses = ["user_id = ?"]
    params = [user_id]
    if date_from:
        clauses.append("date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("date <= ?")
        params.append(date_to)
    where = " AND ".join(clauses)

    has_filter = date_from is not None or date_to is not None
    sql = (
        "SELECT id, date, description, category, amount"
        " FROM expenses WHERE " + where + " ORDER BY date DESC, id DESC"
    )
    if not has_filter:
        sql += " LIMIT ?"
        params.append(limit)

    conn = get_db()
    rows = conn.execute(sql, tuple(params)).fetchall()
    conn.close()

    result = []
    for r in rows:
        dt = datetime.strptime(r["date"], "%Y-%m-%d")
        result.append(
            {
                "id": r["id"],
                "date": f"{dt.day} {dt.strftime('%b %Y')}",
                "description": r["description"],
                "category": r["category"],
                "amount": f"₹{r['amount']:,.2f}",
            }
        )
    return result


def get_category_breakdown(user_id, date_from=None, date_to=None):
    clauses = ["user_id = ?"]
    params = [user_id]
    if date_from:
        clauses.append("date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("date <= ?")
        params.append(date_to)
    where = " AND ".join(clauses)

    conn = get_db()
    rows = conn.execute(
        "SELECT category AS name, SUM(amount) AS raw_total"
        " FROM expenses WHERE " + where + " GROUP BY category ORDER BY raw_total DESC",
        tuple(params),
    ).fetchall()
    conn.close()

    if not rows:
        return []

    grand_total = sum(r["raw_total"] for r in rows)
    raw_pcts = [r["raw_total"] / grand_total * 100 for r in rows]
    floors = [int(p) for p in raw_pcts]
    deficit = 100 - sum(floors)
    remainders = sorted(
        range(len(raw_pcts)), key=lambda i: raw_pcts[i] - floors[i], reverse=True
    )
    for i in remainders[:deficit]:
        floors[i] += 1

    return [
        {
            "name": rows[i]["name"],
            "total": f"₹{rows[i]['raw_total']:,.2f}",
            "pct": floors[i],
        }
        for i in range(len(rows))
    ]
