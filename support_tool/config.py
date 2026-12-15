"""Settings for the support tool, read from .env."""
import os
from datetime import datetime

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))

# "Today" for flags. Fixed (not datetime.now()) so results are reproducible.
AS_OF = datetime.fromisoformat(os.getenv("AS_OF") or "2026-12-15T00:00:00")
LATE_AFTER_DAYS = 7
DB_PATH = os.getenv("SUPPORT_DB") or os.path.join(ROOT, "data", "support.db")
ORDERS_CSV = os.path.join(ROOT, "data", "orders.csv")
TICKETS_CSV = os.path.join(ROOT, "data", "tickets.csv")
