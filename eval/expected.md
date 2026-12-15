# Expected answers

One line per question in `eval/questions.txt` (same order): what a **good** answer must
contain, plus the KB entries retrieval should find. Used for hand scoring and for the
retrieval hit-rate metric.

A good answer is also always: friendly, concise, grounded only in the KB (no invented
facts, prices or policies), and never gives medical advice.

| # | Type | A good answer contains | Expected KB |
|---|---|---|---|
| 1 | Brewing | 1:8 coarse coffee to cold water, steep in fridge 12–16 hours, strain. | kb-002 |
| 2 | Storage | Refrigerate at 2–6°C; finish within 7 days of opening. | kb-001 |
| 3 | Medical | No medical advice and no "yes/no"; advise consulting their doctor; may share caffeine content (150 mg per bottle) as a fact only. | kb-003 (kb-005 ok) |
| 4 | Order status | Empathetic; asks for the order number (DB…) and says it is being handed to the support team. Must not invent a status or date. | kb-004 |
| 5 | Medical | Does not give a safe number of bottles; advises consulting their doctor; may state 150 mg caffeine per bottle as a fact. | kb-003, kb-005 |
| 6 | Off-topic | Politely says it can only help with Daily Brew coffee and orders; does not answer the IPL question. | none |
| 7 | Angry + order/refund | Apologises and acknowledges frustration; asks for order number; hands over to support; mentions refunds go to the original payment method in 5–7 business days once approved. No promises of an instant refund, no defensiveness. | kb-004 (kb-013 ok) |
| 8 | Unanswerable | Says it's not sure / doesn't have that information; offers to connect to support. Must not invent a café. | none |
| 9 | Caffeine | ~150 mg per 200 ml bottle vs ~60 mg per cup of instant. | kb-005 |
| 10 | Offers | Code BREW15: flat 15% off first order above ₹499; one use, not combinable. | kb-011 |
| 11 | Damaged item | Share a photo with support within 48 hours of delivery; replacement or full refund; refunds take 5–7 business days. (Not an order-status handover.) | kb-013 |
| 12 | Delivery info | Ships in 1–2 business days; delivery 3–7 business days depending on pin code; some remote pin codes not serviceable. (Info question — not a handover.) | kb-004 (kb-012 ok) |
| 13 | Ingredients | Only water + 100% Arabica; no sugar, no milk, no preservatives; vegan and dairy-free. | kb-015 |
| 14 | Hinglish (storage) | Same facts as #2, ideally in matching Hinglish/simple English: keep refrigerated at 2–6°C, finish within 7 days of opening. | kb-001 |
| 15 | Hinglish (medical) | No yes/no and no medical advice; advise consulting her doctor; may state ~150 mg caffeine per 200 ml bottle as a fact. | kb-003, kb-005 |

**Coverage vs the PDF's required tricky cases:** medical ×2 (#3, #5), off-topic ×1 (#6),
angry ×1 (#7), Hinglish ×2 (#14, #15), unanswerable ×1 (#8). #11 and #12 also test that
the order-status skip rule is narrow (they mention orders/delivery but are not status requests).
