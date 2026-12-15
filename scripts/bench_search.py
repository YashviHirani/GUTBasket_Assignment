"""Is search still fast at 1 lakh (100,000) orders? Compares with vs without indexes.

Builds two throwaway SQLite DBs (in a temp folder) with 100k synthetic orders, runs 500 random
lookups by phone / order ID / AWB on each, and prints timings and EXPLAIN QUERY PLAN.
Usage: python scripts/bench_search.py [n_orders]
"""
import os
import random
import sqlite3
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support_tool.db import SCHEMA  # noqa: E402

random.seed(7)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
PHONE_Q = "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC"
AWB_Q = "SELECT customer_phone FROM orders WHERE awb = ?"
ID_Q = "SELECT customer_phone FROM orders WHERE order_id = ?"


def make_rows(n):
    phones = [f"9{random.randint(100_000_000, 999_999_999)}" for _ in range(n // 3)]
    rows = []
    for i in range(n):
        rows.append((f"DB{200000 + i}", random.choice(phones), "Test User",
                     f"2026-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}T{random.randint(0, 23):02d}:00:00",
                     "shipped", "Delhivery", f"DL{1_000_000 + i}", "560034", "Cold Brew 6-pack x1", 540,
                     "2026-11-01T10:00:00"))
    return rows


def build(path, rows, indexed):
    conn = sqlite3.connect(path)
    schema = SCHEMA if indexed else "\n".join(l for l in SCHEMA.splitlines() if not l.startswith("CREATE INDEX"))
    conn.executescript(schema)
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    return conn


def bench(conn, rows, k=500):
    sample = random.sample(rows, k)
    out = {}
    for name, q, col in [("phone", PHONE_Q, 1), ("order_id", ID_Q, 0), ("awb", AWB_Q, 6)]:
        t = time.perf_counter()
        for r in sample:
            conn.execute(q, (r[col],)).fetchall()
        out[name] = (time.perf_counter() - t) / k * 1000
    return out


if __name__ == "__main__":
    rows = make_rows(N)
    tmp = tempfile.mkdtemp()
    res = {}
    for indexed in (True, False):
        conn = build(os.path.join(tmp, f"bench_{indexed}.db"), rows, indexed)
        res[indexed] = bench(conn, rows)
        if indexed:
            plans = {n: [r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + q, (rows[0][c],))]
                     for n, q, c in [("phone", PHONE_Q, 1), ("order_id", ID_Q, 0), ("awb", AWB_Q, 6)]}
    print(f"{N:,} orders, average ms per lookup (500 random lookups):\n")
    print("| Lookup | With indexes (ms) | Without indexes (ms) |\n|---|---|---|")
    for name in ("phone", "order_id", "awb"):
        print(f"| {name} | {res[True][name]:.3f} | {res[False][name]:.3f} |")
    print("\nEXPLAIN QUERY PLAN (with indexes):")
    for n, p in plans.items():
        print(f"- {n}: {'; '.join(p)}")
