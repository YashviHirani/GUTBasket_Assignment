"""SQLite schema, indexes and CSV loader.  Run: python -m support_tool.db"""
import csv
import sqlite3

from support_tool.config import DB_PATH, ORDERS_CSV, TICKETS_CSV

SCHEMA = """
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS sent_replies;
CREATE TABLE orders (
  order_id       TEXT PRIMARY KEY,          -- PK = unique B-tree index
  customer_phone TEXT NOT NULL,
  customer_name  TEXT,
  created_at     TEXT NOT NULL,             -- ISO 8601, sorts correctly as text
  status         TEXT NOT NULL,             -- packed | shipped | delivered | returned
  courier        TEXT,
  awb            TEXT,
  pincode        TEXT,
  items          TEXT,
  total          INTEGER,
  shipped_at     TEXT                       -- added column; NULL when packed
);
CREATE TABLE tickets (
  ticket_id      TEXT PRIMARY KEY,
  customer_phone TEXT NOT NULL,
  created_at     TEXT NOT NULL,
  channel        TEXT,
  message        TEXT,
  status         TEXT NOT NULL              -- open | closed
);
CREATE TABLE sent_replies (                 -- replies "sent" from the tool (demo)
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  ticket_id  TEXT NOT NULL,
  reply      TEXT NOT NULL,
  sent_at    TEXT NOT NULL
);
-- Search: phone -> all orders newest first (covers WHERE + ORDER BY, no sort step)
CREATE INDEX idx_orders_phone_created ON orders(customer_phone, created_at DESC);
-- Search by AWB
CREATE INDEX idx_orders_awb ON orders(awb);
-- Late-shipment flag: status = 'shipped' AND shipped_at < cutoff
CREATE INDEX idx_orders_status_shipped ON orders(status, shipped_at);
-- Open tickets per customer
CREATE INDEX idx_tickets_status_phone ON tickets(status, customer_phone);
"""


def connect(path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def build(path: str = DB_PATH, orders_csv: str = ORDERS_CSV, tickets_csv: str = TICKETS_CSV) -> sqlite3.Connection:
    """(Re)create the database from the CSV files."""
    conn = connect(path)
    conn.executescript(SCHEMA)
    with open(orders_csv, encoding="utf-8") as f:
        rows = [(r["order_id"], r["customer_phone"], r["customer_name"], r["created_at"], r["status"],
                 r["courier"] or None, r["awb"] or None, r["pincode"], r["items"], int(r["total"]),
                 r.get("shipped_at") or None) for r in csv.DictReader(f)]
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    with open(tickets_csv, encoding="utf-8") as f:
        trows = [(r["ticket_id"], r["customer_phone"], r["created_at"], r["channel"], r["message"], r["status"])
                 for r in csv.DictReader(f)]
    conn.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?)", trows)
    conn.commit()
    return conn


if __name__ == "__main__":
    c = build()
    n_o = c.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    n_t = c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    print(f"built {DB_PATH}: {n_o} orders, {n_t} tickets")
