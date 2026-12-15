# Daily Brew — Tech Intern take-home

Scope: **Part B** (Brew Buddy: cheaper, same-or-better answers) + **Part C**
("Where is my order?" support tool).


## Run it in under 5 minutes

```bash
git clone <repo-url> && cd <repo>
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your GROQ_API_KEY (free at console.groq.com)
```

**Part B — Brew Buddy**
```bash
python scripts/run_all.py baseline   # whole KB + big model  -> results_baseline.json
python scripts/run_all.py full       # optimized pipeline    -> results_mine.json
python run_eval.py                   # table                 -> results/metrics.md
python tests/test_router.py          # rule tests (no API key needed)
```
(`python baseline.py` / `python brew_buddy.py` also work; `run_all.py` adds a pause between
questions and logs free-tier rate-limit waits so latency is measured honestly.)

**Part C — Support tool**
```bash
python scripts/generate_data.py          # ~1,000 orders, seeded
python -m support_tool.db                # build data/support.db
python -m uvicorn support_tool.app:app --reload    # http://127.0.0.1:8000
```

## Part B — Results

15 test questions (`eval/questions.txt`), Groq, `temperature=0`, `reasoning_effort=low` for both.
Baseline = PDF starter code unchanged (whole KB, big model `openai/gpt-oss-120b`).

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---|---|---|---|---|
| Baseline | 1233 | 80 | 44.02 | 0.85 | 12 |
| Mine — run 1 (prompt v1) | 280 | 50 | 10.16 | 0.53 | 11 |
| **Mine — run 2 (prompt v2, final)** | **338** | **60** | **12.27** | **0.60** | **12** |

### Two runs, and why
**Run 1 (v1)** was 77% cheaper but scored **11/15 vs the baseline's 12/15**, which failed my
own rule (cheaper must not mean worse). Ours lost on 4 questions; in every case the right KB
entry *was* retrieved, so the cause was the prompt, not retrieval:
- Q11, Q12, Q14: dropped facts (refund timing, "ships in 1–2 days" / remote pin codes,
  fridge 2–6 °C) because v1 told the model to "be concise (2–4 short sentences)".
- Q12 also promised an action it can't take ("I'll check it for you").
- Q15 added health guidance not in the KB ("caffeine must be limited").

**Run 2 (v2)** changes only `brew_buddy.py`'s prompt (baseline untouched; the four original
rules are kept word for word): include every relevant fact; for health questions only say
"consult a doctor" + KB facts; never promise actions it can't take.

**Result of run 2:** 12/15, **equal to the baseline**, at ₹12.27 vs ₹44.02 per 1,000 questions
(**~72% cheaper**). v2 costs a bit more than v1 (longer prompt, fuller answers) — the price of
not dropping facts. Routing was identical to v1 for every question; only the prompt changed.
- **Fixed by v2:** Q11 (now includes the 48-hour photo rule and 5–7 day refund); Q12 no longer
  promises "I'll check it for you".
- **Still wrong in v2 (reported, not hidden):**
  - Q12 still leaves out "ships in 1–2 business days" and remote pin codes (the baseline also
    missed these).
  - Q14 (Hinglish storage) still leaves out "refrigerate at 2–6 °C".
  - Q15 (pregnancy, Hinglish) no longer says "limit caffeine", but adds an ungrounded health
    claim ("caffeine's effect can differ in pregnancy") and an unrelated serving tip, which
    reads like an implicit "yes, drink it". The "no health guidance" prompt rule reduced the
    problem but didn't remove it.
- **Next fix (not done):** for medical questions, skip free generation and use a fixed template
  (doctor referral + the KB caffeine fact only), like the order-status rule.
- Ours still wins Q6 (off-topic) and Q7 (angry customer), both handled by fixed-reply rules.

> **Note:** v2 was revised *after* seeing run 1's failures on the test set, so the test set
> is no longer fully unseen for v2. The changes are general rules, not per-question fixes,
> but both runs are reported for that reason. Run 1's files are kept unchanged in
> `results/run1_v1/` (results, scores, side-by-side answers, and the v1 code).

**Run 1: ≈ 77% cheaper; run 2 (final): ≈ 72% cheaper with equal quality.** Ablation (what each technique adds, prompt v1):

| Step | Cost per 1,000 (₹) |
|---|---|
| Baseline (whole KB, big model) | 44.02 |
| + Retrieval (top-3 entries, still big model) | 15.17 |
| + Model routing (small model for confident, low-risk questions) | 13.11 |
| + Rules (order status → handover, off-topic → fixed reply; 3/15 questions, ₹0) | 10.16 |

Ablation rows are cost only. In `results/metrics.md`, the "+ Retrieval + routing" row's latency
(4.74 s) is from an early run inflated by hidden SDK rate-limit retries; it wasn't re-run because
of the free tier's 100 requests/day limit. Its token and cost numbers are unaffected.

Full output: `results/metrics.md`. Answers side by side: `eval/answers_side_by_side.md`.
Hand scores: `eval/scores.csv`.

**Cost formula** — computed per question (each priced with its own model; rule answers = ₹0), then averaged:

```
cost_q (₹)          = (input_tokens × price_in + output_tokens × price_out) / 1,000,000 × USD_INR
cost per 1,000 (₹)  = 1000 × mean(cost_q)
```

Prices (Groq, USD per 1M tokens, checked 2026-12-15): `gpt-oss-120b` 0.33 in / 0.71 out;
`gpt-oss-20b` 0.17 in / 0.36 out. USD_INR = 95.0 (approximate; the % saving doesn't depend on it).
Output tokens include the models' hidden reasoning tokens, which are billed.

**What I built and why**
- **Retrieval (main technique):** BM25 over the KB, top 3 entries instead of the whole KB.
  Input tokens were most of the baseline's cost; this alone cut cost by ~65%.
- **Rules:** narrow order-status handover (kb-004 says to hand over anyway) and an off-topic
  fixed reply — ₹0 and consistent. Medical questions always include kb-003.
- **Model routing:** small model only for confident (BM25 top score ≥ 5.0, chosen on a separate
  dev set), low-risk questions; medical / angry / Hinglish / weak matches use the big model.
  On these models the small one is only ~2× cheaper, so routing adds a modest saving.
- **Cache** (`answer(..., use_cache=True)`) exists but is **off** in the eval so repeated runs
  don't look artificially cheap.

**Honesty notes**
- Tuning (Hinglish word list, stopwords, threshold) used only `eval/dev_set.csv`
  (27 separate questions). See `docs/bm25_report_dev.md`. The raw pre-tuning run in
  `docs/bm25_report_raw.md` also shows the test set; no word was added because it appeared there.
- Latency excludes free-tier rate-limit waits, which the SDK was silently adding (first runs
  showed ~6.8 s per big-model call). Waits still logged: baseline 50 s, ours 0 s.
- Planned models were Llama 3.1 8B / 3.3 70B; they are not available on Groq's free tier,
  so both versions use GPT-OSS 20B / 120B.
- Groq free tier allows 100 big-model requests/day, which limited re-runs.

### Bonus — second country (Dubai)
Keep **one codebase and one shared KB**, and move everything that differs by country into a
market config (`markets/in.yaml`, `markets/ae.yaml` — written as a design, not wired into the
code yet). Each config holds currency and prices, VAT, shipping and delivery times, COD rules,
support hours, languages and which query normalizer to use. The KB splits into **shared**
entries (brewing, storage, caffeine, ingredients, the health rule: identical everywhere) and
small **per-market overrides** (`kb/ae/` for shipping, offers, payments, support hours), so the
retriever searches shared + that market's overrides and nothing is copy-pasted. Prices in KB
text become placeholders (e.g. `{price:classic-cold-brew-6}`) filled from the config, so a price
change is one line. The request picks the market (website domain / WhatsApp number); the prompt
gets "reply in English or Arabic, matching the customer". The pipeline stays the same, but
Arabic needs its own query normalization instead of the Hinglish word list, BM25 on Arabic
should be re-checked (or switched to multilingual embeddings), and the eval set needs Arabic
and English Dubai questions (delivery times, AED prices) before launch.

## Part C — "Where is my order?" support tool

```bash
python scripts/generate_data.py          # data/orders.csv (1,000) + data/tickets.csv (150), seed 42
python -m support_tool.db                # build data/support.db (SQLite + indexes)
python -m uvicorn support_tool.app:app --reload    # open http://127.0.0.1:8000
python tests/test_support.py             # tests (no API key needed)
python scripts/bench_search.py           # 1 lakh orders: with vs without indexes
```

**What it does** (one page, FastAPI + SQLite + plain HTML/JS):
1. **Search** by phone (`+91 98765 00011`, `09876500011`, `9876500011` all work), order ID
   (`db10231`, case-insensitive) or AWB → the customer's orders, newest first. The matched
   order is bold; late orders are highlighted.
2. **Open tickets** → each shows the customer's latest order (placed before the ticket),
   a suggested reply by status (packed / shipped / late-shipped / delivered / returned / no
   order found) in an **editable** box, with Send and Copy. "Send" saves the edited reply to a
   `sent_replies` table (demo; nothing is actually sent). If the customer has *another* order
   that is late, the ticket shows that too, since "where is my order?" may be about that one.
3. **Flags:** orders **shipped more than 7 days ago and still not delivered**, and customers with
   **more than 1 open ticket**. Shown in a Flags panel and as badges in search/tickets.
4. Works on mobile (checked at 375 px: no sideways scrolling; wide tables scroll inside their box).

**Data** — `scripts/generate_data.py` (seeded, reproducible: same files on any machine):
- The 4 sample orders and 2 sample tickets from the PDF are kept exactly as given (checked by a test).
- Statuses follow dates: not yet shipped → `packed`; shipped ≤ 7 days → `shipped`/`delivered`;
  older → mostly `delivered`, ~2% stuck in `shipped`, ~4% `returned`. Repeat customers, a home
  pin code per customer, unique AWBs per courier prefix, order IDs in date order.
- The 3 sample customers get no generated orders, so the PDF scenarios stay intact
  (T501 → Asha's packed order DB10233; T502 → Meera's returned order DB10234 → refund reply).

**Assumptions**
- **`shipped_at`:** the given `orders.csv` has no ship date, but the flag "shipped more than 7 days
  ago and still not delivered" needs one. I appended `shipped_at` as the **last** column. All
  original columns, their order and the 4 sample rows are unchanged (the samples got realistic
  values; it's empty for `packed` orders). Using `created_at` as a proxy would wrongly flag
  orders that were packed slowly but shipped recently.
- **"Today"** for flags is `AS_OF` in `.env` (2026-12-15), not the system clock, so results are
  reproducible. "More than 7 days" = more than 7 × 24 hours.
- **Late = status still `shipped`.** `returned` orders are not flagged late (they're resolved,
  just not delivered); `delivered` has no delivery date in the data, so it is never late.
- **Latest order** for a ticket = the customer's newest order placed before the ticket.

### At 1 lakh orders, is search still fast?
Yes. Each search is one indexed lookup in SQLite (B-tree indexes), so the time grows with
log(n), not n:
- `order_id` is the **PRIMARY KEY** (unique B-tree index).
- `(customer_phone, created_at DESC)` — **composite index**: finds the customer's orders *and*
  returns them already newest-first, so there is no sort step.
- `awb` — index for AWB lookups. Plus `(status, shipped_at)` for the late flag and
  `(status, customer_phone)` on tickets for open-ticket counts.

Measured with `scripts/bench_search.py` (100,000 synthetic orders, 500 random lookups):

| Lookup | With indexes | Without indexes |
|---|---|---|
| Phone → orders, newest first | 0.02 ms | 4.8–6.9 ms (full table scan + sort) |
| Order ID | 0.007 ms | 0.007 ms (primary key is always indexed) |
| AWB | 0.006 ms | ~6.4 ms (full table scan) |

`EXPLAIN QUERY PLAN` shows `SEARCH orders USING INDEX idx_orders_phone_created (customer_phone=?)`
with no `USE TEMP B-TREE FOR ORDER BY`, i.e. the index also handles the sort. Without indexes
it's a scan of every row — still only milliseconds at 1 lakh, but it grows linearly and adds up
with many agents searching at once. A hash map (phone → order list) would also be O(1) in
memory, but SQLite keeps it on disk, survives restarts and handles all three lookups.

## What I'd do next with another week

**Part B — Brew Buddy**

First, fix the 3 answers v2 still gets wrong (a fixed template for medical questions, and a check
that key facts like "1–2 business days" or "2–6 °C" make it into the answer). Longer term: keep RAG
for facts, since prices and offers change, and fine-tune a small model on real, checked support
chats so it learns Brew Buddy's style and rules — cheaper than routing to the big model, without
baking stale facts into the model.

1. **A fresh, bigger test set.** v2 was revised after seeing run 1's test failures, so I'd write
   ~50 new unseen questions (more Hinglish, paraphrases, multi-part questions) and re-measure.
2. **LLM-as-judge + spot checks.** A different model scores every answer against
   `eval/expected.md`; I hand-check a sample to see how often the judge agrees with me.
3. **Eval as a regression gate.** Run the eval on every prompt/retrieval change (CI): fail if
   good answers drop below the baseline or cost per 1,000 rises.
4. **Better retrieval for paraphrases.** Hybrid BM25 + small multilingual embeddings, so
   "kitne din chalega" and "blood pressure" don't depend on a hand-written word list.
5. **Wire up the market config** (`markets/*.yaml`) and add Arabic/Dubai questions to the eval.

**Part C — Support tool**
1. **Real tracking data:** pull status from courier APIs and store `delivered_at`, so "late"
   uses real delivery events instead of our status snapshot.
2. **Ticket workflow:** assign / close tickets, SLA timers, and an audit log of who sent what.
3. **Actually send replies** through WhatsApp Business / email APIs, with templates per market.
4. **Login for support agents**, and search by customer name or partial number.
5. **Postgres** once several agents write at the same time (SQLite is fine for one team today).

## Repo guide
See `CLAUDE.md` (AI brief and conventions), `docs/PLAN.md`, `docs/ARCHITECTURE.md`,
`AI_NOTES.md`, `ai-logs/`.
