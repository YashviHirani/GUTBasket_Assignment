# Results

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---|---|---|---|---|
| Baseline (whole KB, big model) | 1233 | 80 | 44.02 | 0.85 | 12 |
| + Retrieval only (top-3, big model) | 349 | 63 | 15.17 | 0.87 | — |
| + Retrieval + routing | 349 | 61 | 13.11 | 4.74 | — |
| Mine v1 — run 1 (prompt v1) | 280 | 50 | 10.16 | 0.53 | 11 |
| Mine v2 — run 2 (prompt v2, revised after run 1) | 280 | 50 | 10.16 | 0.53 | _to score_ |

**Cost formula (per question, then averaged):**

`cost_q (₹) = (input_tokens × price_in + output_tokens × price_out) / 1,000,000 × USD_INR`; rule answers = ₹0.  
`cost per 1,000 (₹) = 1000 × mean(cost_q)`

Prices (USD / 1M tokens, Groq, checked 2026-12-15): `openai/gpt-oss-120b` in 0.33 / out 0.71; `openai/gpt-oss-20b` in 0.17 / out 0.36. USD_INR = 95.0. Output tokens include the models' hidden reasoning tokens (billed).

**Latency** = API time per question, excluding free-tier rate-limit waits (runs via `scripts/run_all.py`, with a pause between questions). Rate-limit waits that still happened: Baseline (whole KB, big model): 50s, + Retrieval only (top-3, big model): 55s, + Retrieval + routing: 0s, Mine v1 — run 1 (prompt v1): 0s, Mine v2 — run 2 (prompt v2, revised after run 1): 0s. Rule-based answers take ~0 s.

## Routing (ours, 15 test questions)

llm-big: 8, llm-small: 4, off_topic: 1, order_status: 2

Retrieval hit rate (expected KB entry sent to the model, or handled by a rule): **13/13** answerable questions.
