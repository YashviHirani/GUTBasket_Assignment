"""Suggested replies by order status. Support edits them before sending."""
from datetime import datetime, timedelta


def _first_name(name: str | None) -> str:
    return (name or "there").split()[0]


def _fmt(dt_iso: str | None) -> str:
    return datetime.fromisoformat(dt_iso).strftime("%d %b") if dt_iso else "?"


def suggest_reply(order: dict | None, customer_name: str | None = None, late: bool = False) -> str:
    """Return a suggested reply for the customer's latest order."""
    if order is None:
        return (f"Hi {_first_name(customer_name)}, thanks for reaching out! We couldn't find an order "
                "for this number. Could you share your order ID (it starts with DB) or the phone "
                "number used at checkout?")
    name = _first_name(order["customer_name"])
    oid, status = order["order_id"], order["status"]
    if status == "packed":
        return (f"Hi {name}, your order {oid} is packed and will be handed to the courier within "
                "1–2 business days. You'll get the tracking details as soon as it ships.")
    if status == "shipped" and late:
        return (f"Hi {name}, sorry for the delay! Your order {oid} shipped on {_fmt(order['shipped_at'])} "
                f"with {order['courier']} (AWB {order['awb']}) and is taking longer than usual. We've "
                "raised it with the courier and will update you within 24 hours.")
    if status == "shipped":
        return (f"Hi {name}, your order {oid} shipped on {_fmt(order['shipped_at'])} with "
                f"{order['courier']}. Tracking number (AWB): {order['awb']}. Delivery usually takes "
                "3–7 business days depending on your pin code.")
    if status == "delivered":
        return (f"Hi {name}, our records show order {oid} was delivered by {order['courier']} "
                f"(AWB {order['awb']}). If you haven't received it, or something arrived damaged or "
                "wrong, please reply with a photo and we'll sort it out right away.")
    if status == "returned":
        return (f"Hi {name}, your order {oid} was returned to our warehouse. Your refund is being "
                "processed and will reach your original payment method within 5–7 business days.")
    return f"Hi {name}, thanks for reaching out about order {oid}. Let me check and get back to you."
