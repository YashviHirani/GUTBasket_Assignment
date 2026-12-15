"""Run: python tests/test_support.py   (needs data/: python scripts/generate_data.py)"""
import csv
import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support_tool import queries  # noqa: E402
from support_tool.db import build  # noqa: E402

AS_OF = datetime(2026, 12, 15)
ORIGINAL_ORDERS = [  # exactly as given in the PDF (10 original columns)
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", "540"],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", "798"],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", "747"],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", "540"],
]
ORIGINAL_COLS = ["order_id", "customer_phone", "customer_name", "created_at", "status", "courier", "awb", "pincode", "items", "total"]

conn = build(os.path.join(tempfile.mkdtemp(), "test.db"))


def test_original_rows_and_columns_unchanged():
    rows = list(csv.reader(open("data/orders.csv", encoding="utf-8")))
    assert rows[0][:10] == ORIGINAL_COLS and rows[0][10] == "shipped_at"
    for given, actual in zip(ORIGINAL_ORDERS, rows[1:5]):
        assert actual[:10] == given
    assert 990 <= len(rows) - 1 <= 1010
    t = list(csv.reader(open("data/tickets.csv", encoding="utf-8")))
    assert t[1] == ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"]
    assert t[2] == ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"]


def test_classify_query():
    assert queries.classify_query("+91 98765 00011") == ("phone", "9876500011")
    assert queries.classify_query("098765-00011") == ("phone", "9876500011")
    assert queries.classify_query("db10231") == ("order_id", "DB10231")
    assert queries.classify_query("dl883201") == ("awb", "DL883201")
    assert queries.classify_query("hello")[0] == "unknown"


def test_search_all_three_ways_newest_first():
    by_phone = queries.search(conn, "9876500011", AS_OF)
    by_order = queries.search(conn, "DB10231", AS_OF)
    by_awb = queries.search(conn, "DL883201", AS_OF)
    ids = [o["order_id"] for o in by_phone["orders"]]
    assert ids == [o["order_id"] for o in by_order["orders"]] == [o["order_id"] for o in by_awb["orders"]]
    assert {"DB10231", "DB10233"} <= set(ids)
    dates = [o["created_at"] for o in by_phone["orders"]]
    assert dates == sorted(dates, reverse=True)
    assert queries.search(conn, "DB99999", AS_OF)["customer"] is None


def test_late_flag():
    late_ids = {o["order_id"] for o in queries.flags(conn, AS_OF)["late_shipments"]}
    assert "DB10231" in late_ids                    # shipped 21 Nov, still 'shipped' on 15 Dec
    assert not {"DB10232", "DB10233", "DB10234"} & late_ids   # delivered / packed / returned
    for o in queries.flags(conn, AS_OF)["late_shipments"]:
        shipped = datetime.fromisoformat(o["shipped_at"])
        assert o["status"] == "shipped" and (AS_OF - shipped).total_seconds() > 7 * 86400


def test_multi_ticket_flag_and_replies():
    multi = queries.flags(conn, AS_OF)["multi_ticket_customers"]
    assert multi and all(c["open_tickets"] > 1 for c in multi)
    tickets = {t["ticket_id"]: t for t in queries.open_tickets(conn, AS_OF)}
    t501, t502 = tickets["T501"], tickets["T502"]
    assert t501["order"]["order_id"] == "DB10233"          # latest order placed before the ticket
    assert "packed" in t501["suggested_reply"]
    assert t501["other_late_orders"] == ["DB10231"]          # older order is late: surfaced too
    assert t502["order"]["order_id"] == "DB10234" and "refund" in t502["suggested_reply"].lower()


def test_reply_for_every_status():
    from support_tool.replies import suggest_reply
    base = {"order_id": "DB1", "customer_name": "Asha R", "courier": "Delhivery", "awb": "DL1", "shipped_at": "2026-11-21T16:30:00"}
    for status, word in [("packed", "packed"), ("shipped", "AWB"), ("delivered", "delivered"), ("returned", "refund")]:
        assert word in suggest_reply({**base, "status": status})
    assert "delay" in suggest_reply({**base, "status": "shipped"}, late=True)
    assert "couldn't find" in suggest_reply(None, "Asha R")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all support tool tests passed")
