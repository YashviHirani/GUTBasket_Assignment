"""Search, open tickets and flags. Pure query logic over a sqlite3 connection."""
import re
import sqlite3
from datetime import datetime, timedelta

from support_tool.config import AS_OF, LATE_AFTER_DAYS
from support_tool.replies import suggest_reply


def late_cutoff(as_of: datetime = AS_OF) -> str:
    return (as_of - timedelta(days=LATE_AFTER_DAYS)).strftime("%Y-%m-%dT%H:%M:%S")


def is_late(order: dict, as_of: datetime = AS_OF) -> bool:
    """Shipped more than 7 days ago and still not delivered (status still 'shipped')."""
    return order["status"] == "shipped" and bool(order["shipped_at"]) and order["shipped_at"] < late_cutoff(as_of)


def classify_query(q: str) -> tuple[str, str]:
    """Detect what the support agent typed: ('phone'|'order_id'|'awb'|'unknown', normalized value)."""
    raw = q.strip()
    digits = re.sub(r"\D", "", raw)
    if re.fullmatch(r"[+\d\s\-()]+", raw) and len(digits) >= 10:
        return "phone", digits[-10:]                   # +91 98765 00011 -> 9876500011
    compact = re.sub(r"[\s\-]", "", raw).upper()
    if re.fullmatch(r"DB\d+", compact):
        return "order_id", compact
    if re.fullmatch(r"[A-Z]{2}\d{4,}", compact):
        return "awb", compact
    return "unknown", raw


def _rows(cur) -> list[dict]:
    return [dict(r) for r in cur.fetchall()]


def open_ticket_counts(conn: sqlite3.Connection) -> dict[str, int]:
    cur = conn.execute("SELECT customer_phone, COUNT(*) AS n FROM tickets WHERE status = 'open' GROUP BY customer_phone")
    return {r["customer_phone"]: r["n"] for r in cur.fetchall()}


def search(conn: sqlite3.Connection, q: str, as_of: datetime = AS_OF) -> dict:
    """Look up by phone, order ID or AWB; return that customer's orders, newest first."""
    kind, value = classify_query(q)
    phone = None
    if kind == "phone":
        phone = value
    elif kind in ("order_id", "awb"):
        col = "order_id" if kind == "order_id" else "awb"
        row = conn.execute(f"SELECT customer_phone FROM orders WHERE {col} = ?", (value,)).fetchone()
        phone = row["customer_phone"] if row else None
    if phone is None:
        return {"query": q, "kind": kind, "customer": None, "orders": []}

    orders = _rows(conn.execute(
        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC", (phone,)))
    for o in orders:
        o["late"] = is_late(o, as_of)
        o["matched"] = (kind == "order_id" and o["order_id"] == value) or (kind == "awb" and o["awb"] == value)
    n_open = open_ticket_counts(conn).get(phone, 0)
    name = orders[0]["customer_name"] if orders else None
    return {"query": q, "kind": kind,
            "customer": {"phone": phone, "name": name, "open_tickets": n_open, "multi_ticket": n_open > 1},
            "orders": orders}


def latest_order(conn: sqlite3.Connection, phone: str, before: str | None = None) -> dict | None:
    """Customer's latest order placed before the ticket (falls back to their latest order)."""
    if before:
        row = conn.execute("SELECT * FROM orders WHERE customer_phone = ? AND created_at <= ? "
                           "ORDER BY created_at DESC LIMIT 1", (phone, before)).fetchone()
        if row:
            return dict(row)
    row = conn.execute("SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
                       (phone,)).fetchone()
    return dict(row) if row else None


def open_tickets(conn: sqlite3.Connection, as_of: datetime = AS_OF) -> list[dict]:
    """Every open ticket with the customer's latest order, a suggested reply and flags."""
    counts = open_ticket_counts(conn)
    tickets = _rows(conn.execute("SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at DESC"))
    for t in tickets:
        order = latest_order(conn, t["customer_phone"], before=t["created_at"])
        late = bool(order) and is_late(order, as_of)
        if order:
            order["late"] = late
        t["order"] = order
        t["open_tickets_for_customer"] = counts.get(t["customer_phone"], 0)
        t["multi_ticket"] = t["open_tickets_for_customer"] > 1
        t["suggested_reply"] = suggest_reply(order, late=late)
        # The latest order may not be the one they're asking about: surface other late orders too.
        t["other_late_orders"] = [o["order_id"] for o in _rows(conn.execute(
            "SELECT order_id FROM orders WHERE customer_phone = ? AND status = 'shipped' AND shipped_at < ?",
            (t["customer_phone"], late_cutoff(as_of)))) if not order or o["order_id"] != order["order_id"]]
    return tickets


def flags(conn: sqlite3.Connection, as_of: datetime = AS_OF) -> dict:
    """Late shipments and customers with more than one open ticket."""
    late = _rows(conn.execute(
        "SELECT * FROM orders WHERE status = 'shipped' AND shipped_at < ? ORDER BY shipped_at",
        (late_cutoff(as_of),)))
    for o in late:
        # one decimal, so an order shipped 7 days + a few hours ago shows 7.3, not "7"
        o["days_since_ship"] = round((as_of - datetime.fromisoformat(o["shipped_at"])).total_seconds() / 86400, 1)
    multi = _rows(conn.execute(
        "SELECT t.customer_phone, COUNT(*) AS open_tickets, "
        "(SELECT customer_name FROM orders o WHERE o.customer_phone = t.customer_phone LIMIT 1) AS customer_name "
        "FROM tickets t WHERE t.status = 'open' GROUP BY t.customer_phone HAVING COUNT(*) > 1 "
        "ORDER BY open_tickets DESC"))
    return {"as_of": as_of.isoformat(), "late_shipments": late, "multi_ticket_customers": multi}
