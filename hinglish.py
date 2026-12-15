"""General Hinglish -> English word list used to expand queries before BM25.

Written as a general support-chat vocabulary (time, quantity, storage, making, ordering,
payments, problems), NOT from the eval test questions. Tuned only on eval/dev_set.csv.
Each Hinglish word maps to English words that appear in typical KB wording.
"""

HINGLISH_MAP: dict[str, str] = {
    # question words / quantity / time
    "kaise": "how", "kaisa": "how", "kya": "what", "kab": "when", "kahan": "where",
    "kitna": "how much", "kitne": "how many", "kitni": "how much",
    "din": "days", "hafte": "weeks", "hafta": "week", "mahine": "months", "ghante": "hours",
    "baad": "after", "pehle": "first before", "abhi": "now", "tak": "until",
    # shelf life / storage
    "chalega": "last finish within days", "chalegi": "last finish within days",
    "chalta": "last finish within days", "tikega": "last finish within days",
    "kharab": "spoil bad", "rakhna": "store keep", "rakhe": "store keep", "rakhu": "store keep",
    "kholne": "opening opened", "khulne": "opening opened", "khula": "opened", "khuli": "opened",
    "thanda": "cold chilled", "thandi": "cold chilled", "garam": "hot", "fridge": "refrigerated",
    # making / drinking
    "ghar": "home", "banate": "make", "banana": "make", "banaye": "make", "banau": "make",
    "pani": "water", "doodh": "milk", "cheeni": "sugar", "shakkar": "sugar",
    "pi": "drink", "pee": "drink", "peena": "drink", "piye": "drink",
    "sakti": "can", "sakta": "can", "sakte": "can",
    # orders / delivery
    "mangaya": "ordered order", "mangwaya": "ordered order",
    "aaya": "arrived", "aayi": "arrived", "aaye": "arrived", "pahuncha": "arrived delivered",
    "pahunchega": "delivery arrive", "lagenge": "take", "lagega": "take", "lagta": "take",
    "nahi": "not", "nhi": "not", "mila": "received", "mili": "received",
    # money / problems
    "paisa": "money refund", "paise": "money refund", "wapas": "refund return",
    "kat": "deducted", "kata": "deducted", "toota": "damaged broken", "tooti": "damaged broken",
    "galat": "wrong", "milega": "get available", "milegi": "get available", "sasta": "discount",
    "daam": "price cost", "keemat": "price cost", "karu": "do", "karun": "do", "karein": "do",
    "madad": "help support", "hua": "",
}
