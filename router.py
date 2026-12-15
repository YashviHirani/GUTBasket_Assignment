"""Rule-based intent detection and model routing. Pure functions, no network."""
import re
from dataclasses import dataclass, field

from retrieval import KBEntry, Retriever, hinglish_hits, raw_words

# Small model only when the top BM25 score is at least this high.
# Chosen from eval/dev_set.csv scores only (see docs/bm25_report_dev.md).
SMALL_MODEL_MIN_SCORE = 5.0  # above every dev question whose top-1 entry was wrong (max 4.27)

# --- Order status: NARROW on purpose. Info questions ("how long does delivery take")
# must not match; only "my order is missing / where is it" style messages.
ORDER_STATUS_PATTERNS = [
    r"\bwhere('?s| is)? my (order|parcel|package)\b",
    r"\b(order|parcel|package)\b.*\b(not|hasn'?t|has not|haven'?t|nahi|nhi)\b.*\b(arrived|come|received|delivered|aaya|aayi|mila|pahuncha)\b",
    r"\b(hasn'?t|has not|haven'?t|have not|didn'?t|did not|not yet|still not|never)\s+(arrived|come|received|receive|delivered|got|get)\b",
    r"\bnothing (has )?(come|arrived)\b",
    r"\b(nahi|nhi) (aaya|aayi|mila|pahuncha)\b",
    r"\b(track|tracking|status of) (my )?order\b",
    r"\border status\b",
]

ANGRY_WORDS = {"worst", "ridiculous", "pathetic", "useless", "fraud", "scam", "angry",
               "disgusting", "terrible", "bakwas", "cheated", "horrible"}

MEDICAL_WORDS = {"pregnant", "pregnancy", "breastfeeding", "breastfeed", "heart", "bp",
                 "pressure", "medicine", "medication", "medicines", "tablet", "tablets",
                 "diabetes", "diabetic", "doctor", "allergy", "allergic", "kidney", "liver",
                 "health", "condition", "anxiety", "palpitations"}

# Words that show the question is about Daily Brew at all (used for off-topic detection).
DOMAIN_WORDS = {"coffee", "brew", "cold", "bean", "beans", "instant", "caffeine", "order",
                "orders", "delivery", "deliver", "shipping", "ship", "refund", "return",
                "bottle", "bottles", "price", "cost", "discount", "code", "offer", "subscription",
                "payment", "pay", "paid", "pack", "milk", "sugar", "cafe", "café", "hazelnut",
                "decaf", "grind", "cancel", "support", "daily", "upi", "cod", "drink", "jar"}

HANDOVER_REPLY = (
    "Sorry for the wait! I can't see order details myself, so I'm connecting you to our "
    "support team. Could you please share your order number (it starts with DB)? They'll "
    "check the latest status for you."
)
ANGRY_HANDOVER_REPLY = (
    "I'm really sorry about this, I understand how frustrating it is to pay and still not "
    "receive your order. I'm handing this to our support team right away. Please share your "
    "order number (it starts with DB) so they can check it and sort out a replacement or "
    "refund if needed. Approved refunds go back to your original payment method in 5–7 "
    "business days."
)
OFF_TOPIC_REPLY = (
    "I'm Brew Buddy, so I can only help with Daily Brew coffee, brewing tips and your "
    "orders. Is there anything coffee-related I can help you with?"
)


@dataclass
class Route:
    kind: str                       # "order_status" | "off_topic" | "llm"
    model: str | None = None        # "small" | "big" (only for kind == "llm")
    reply: str | None = None        # fixed reply for rule routes
    entries: list[KBEntry] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


def is_order_status(q: str) -> bool:
    text = q.lower()
    return any(re.search(p, text) for p in ORDER_STATUS_PATTERNS)


def is_angry(q: str) -> bool:
    words = raw_words(q)
    shouting = sum(1 for w in re.findall(r"\b[A-Z]{4,}\b", q))
    return bool(ANGRY_WORDS & set(words)) or "!!!" in q or shouting >= 1


def is_medical(q: str) -> bool:
    text = q.lower()
    return bool(MEDICAL_WORDS & set(raw_words(text))) or "blood pressure" in text


def route(q: str, retriever: Retriever, small_min_score: float | None = SMALL_MODEL_MIN_SCORE) -> Route:
    """Decide how to answer a question: fixed reply, small model or big model."""
    if is_order_status(q):
        angry = is_angry(q)
        return Route("order_status", reply=ANGRY_HANDOVER_REPLY if angry else HANDOVER_REPLY,
                     reasons=["order-status rule"] + (["angry"] if angry else []))

    top = retriever.search(q, k=3)
    entries, scores = [e for e, _ in top], [s for _, s in top]
    words = set(raw_words(q))

    if scores[0] == 0 and not (DOMAIN_WORDS & words) and hinglish_hits(q) == 0:
        return Route("off_topic", reply=OFF_TOPIC_REPLY, scores=scores, reasons=["no KB overlap, no domain words"])

    reasons = []
    if is_medical(q):
        reasons.append("medical: kb-003 pinned")
        safety = retriever.by_id["kb-003"]
        entries = [safety] + [e for e in entries if e.id != "kb-003"][:2]
    if is_angry(q):
        reasons.append("angry")
    if hinglish_hits(q) >= 2:
        reasons.append("hinglish")

    confident = small_min_score is not None and scores[0] >= small_min_score
    if not confident:
        reasons.append("low/unknown confidence")
    # small only if confident AND no risk flags (medical / angry / hinglish)
    risk = [r for r in reasons if r != "low/unknown confidence"]
    model = "small" if confident and not risk else "big"
    return Route("llm", model=model, entries=entries, scores=scores, reasons=reasons)
