"""Grow data/orders.csv to ~1,000 rows and data/tickets.csv to ~150 rows (seeded, reproducible).

- The 4 sample orders and 2 sample tickets from the PDF are written first, unchanged.
- `shipped_at` is ADDED as the last column of orders.csv (assumption, see README): the
  "shipped more than 7 days ago" flag needs a ship date, which the original schema lacks.
  It is empty for `packed` orders. The 4 samples get realistic values.
- Statuses are consistent with dates relative to AS_OF (.env, default 2026-12-15T00:00:00).

Usage: python scripts/generate_data.py [n_orders] [n_tickets]
"""
import csv
import os
import random
import sys
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from support_tool.config import AS_OF  # noqa: E402

random.seed(42)

ORDER_COLS = ["order_id", "customer_phone", "customer_name", "created_at", "status",
              "courier", "awb", "pincode", "items", "total", "shipped_at"]
TICKET_COLS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]

# --- Sample rows from the PDF, unchanged (+ shipped_at as the added last column) ---
SAMPLE_ORDERS = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", "540", "2026-11-21T16:30:00"],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", "798", "2026-11-22T11:05:00"],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", "747", ""],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", "540", "2026-11-19T15:10:00"],
]
SAMPLE_TICKETS = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

# Product names follow the sample rows; prices match kb-008.
PRODUCTS = [("Cold Brew 6-pack", 540), ("Hazelnut Cold Brew 6-pack", 570),
            ("Beans 250g", 399), ("Instant Coffee", 249)]
COURIERS = [("Delhivery", "DL"), ("BlueDart", "BD"), ("Ecom Express", "EE"),
            ("Xpressbees", "XB"), ("Shadowfax", "SF")]
PINCODES = ["560034", "560076", "560102", "400050", "400076", "400703", "110017", "110085",
            "122002", "201301", "500032", "500081", "600040", "600119", "411014", "411045",
            "380015", "380054", "700091", "700156", "302017", "226010", "682024", "641004"]
FIRST = ["Aarav", "Vivaan", "Aditya", "Arjun", "Sai", "Reyansh", "Krishna", "Ishaan", "Rohan",
         "Kabir", "Ananya", "Diya", "Isha", "Kavya", "Priya", "Sneha", "Pooja", "Neha", "Riya",
         "Meera", "Asha", "Rohit", "Rahul", "Karan", "Nikhil", "Tanvi", "Shreya", "Aditi",
         "Varun", "Siddharth", "Zoya", "Farhan", "Harpreet", "Gurleen", "Lakshmi", "Arun",
         "Deepak", "Swati", "Manish", "Jaya"]
LAST_INITIALS = list("ABCDGHIJKMNPRSTVY")

TICKET_MESSAGES = {
    "packed": ["when will my order ship?", "order placed 2 days back, still not shipped?",
               "kab dispatch hoga mera order?"],
    "shipped": ["where is my order??", "tracking not updating, where is my parcel",
                "order kab aayega? it's been many days", "still not delivered, please check"],
    "delivered": ["it says delivered but I didn't get it", "received wrong item",
                  "one bottle was leaking"],
    "returned": ["I never got my coffee, refund please", "when will I get my refund?",
                 "refund status?"],
}


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def add_business_days(dt: datetime, days: int) -> datetime:
    while days > 0:
        dt += timedelta(days=1)
        if dt.weekday() < 5:
            days -= 1
    return dt


def make_customers(n: int) -> list[tuple[str, str, str]]:
    """(phone, name, home pincode). The 3 PDF sample customers are excluded on purpose, so
    their scenarios (T501 packed order, T502 returned order) stay exactly as given."""
    used = {"9876500011", "9876500022", "9876500033"}
    customers = []
    while len(customers) < n:
        phone = random.choice(["98", "97", "96", "91", "88", "79", "70"]) + f"{random.randint(0, 99_999_999):08d}"
        if phone not in used:
            used.add(phone)
            customers.append((phone, f"{random.choice(FIRST)} {random.choice(LAST_INITIALS)}", random.choice(PINCODES)))
    return customers


def make_order(i: int, phone: str, name: str, pincode: str, used_awbs: set) -> list[str]:
    created = AS_OF - timedelta(days=random.uniform(0.2, 33), minutes=random.randint(0, 600))
    lines = random.sample(PRODUCTS, k=random.choices([1, 2], weights=[75, 25])[0])
    qtys = [random.choices([1, 2, 3], weights=[70, 22, 8])[0] for _ in lines]
    items = "; ".join(f"{p} x{q}" for (p, _), q in zip(lines, qtys))
    total = sum(price * q for (_, price), q in zip(lines, qtys))

    shipped = add_business_days(created, random.choice([1, 1, 2])).replace(
        hour=random.randint(10, 19), minute=random.randint(0, 59), second=0)
    days_since_ship = (AS_OF - shipped).total_seconds() / 86400  # exact, same rule as the late flag
    if shipped > AS_OF:
        status = "packed"
    elif days_since_ship <= 2:
        status = "shipped"
    elif days_since_ship <= 7:
        status = random.choices(["shipped", "delivered"], weights=[45, 55])[0]
    else:  # most old orders are delivered; a few are stuck in transit or returned
        status = random.choices(["delivered", "shipped", "returned"], weights=[94, 2, 4])[0]

    if status == "packed":
        courier = awb = shipped_at = ""
    else:
        courier, prefix = random.choice(COURIERS)
        while True:
            awb = f"{prefix}{random.randint(100000, 999999)}"
            if awb not in used_awbs:
                used_awbs.add(awb)
                break
        shipped_at = iso(shipped)
    return [f"DB{i}", phone, name, iso(created), status, courier, awb,
            pincode if random.random() < 0.9 else random.choice(PINCODES), items, str(total), shipped_at]


def main(n_orders: int = 1000, n_tickets: int = 150) -> None:
    customers = make_customers(420)
    used_awbs = {r[6] for r in SAMPLE_ORDERS if r[6]}
    generated = []
    for _ in range(n_orders - len(SAMPLE_ORDERS)):
        # repeat customers: a third of orders come from the first 60 customers
        phone, name, pin = random.choice(customers[:60] if random.random() < 0.33 else customers)
        generated.append(make_order(0, phone, name, pin, used_awbs))
    # Order IDs follow order date: older than the first sample -> counting down from DB10230,
    # the rest -> counting up from DB10235 (samples keep DB10231-DB10234).
    generated.sort(key=lambda o: o[3])
    older = [o for o in generated if o[3] < SAMPLE_ORDERS[3][3]]
    newer = [o for o in generated if o[3] >= SAMPLE_ORDERS[3][3]]
    assert len(older) <= 230, "too many old orders to fit DB10000-DB10230"
    for k, o in enumerate(reversed(older)):
        o[0] = f"DB{10230 - k}"
    for k, o in enumerate(newer):
        o[0] = f"DB{10235 + k}"
    orders = [list(r) for r in SAMPLE_ORDERS] + older + newer

    tickets = [list(t) for t in SAMPLE_TICKETS]
    latest = {}
    for o in orders:
        if o[1] not in latest or o[3] > latest[o[1]][3]:
            latest[o[1]] = o
    candidates = [o for o in latest.values() if o[1] not in ("9876500011", "9876500022", "9876500033")]
    t_id = 503
    repeaters = set(random.sample([o[1] for o in candidates], 12))  # customers who follow up
    while len(tickets) < n_tickets:
        o = random.choice(candidates)
        created = datetime.fromisoformat(o[3]) + timedelta(days=random.uniform(1, 10))
        if created > AS_OF:
            created = AS_OF - timedelta(hours=random.randint(1, 20))
        status = "open" if (o[4] != "delivered" or random.random() < 0.3) and random.random() < 0.6 else "closed"
        n = 2 if o[1] in repeaters else 1
        for k in range(n):
            if len(tickets) >= n_tickets:
                break
            tickets.append([f"T{t_id}", o[1], iso(created + timedelta(hours=6 * k)),
                            random.choice(["whatsapp", "email", "whatsapp", "instagram"]),
                            random.choice(TICKET_MESSAGES[o[4]]), "open" if n == 2 else status])
            t_id += 1
        if o[1] in repeaters:
            repeaters.discard(o[1])

    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "orders.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(ORDER_COLS)
        w.writerows(orders)
    with open(os.path.join(ROOT, "data", "tickets.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(TICKET_COLS)
        w.writerows(tickets)
    print(f"wrote {len(orders)} orders, {len(tickets)} tickets (AS_OF {iso(AS_OF)})")


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:]]
    main(*args)
