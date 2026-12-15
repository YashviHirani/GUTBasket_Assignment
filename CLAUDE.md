# CLAUDE.md — Project context for AI coding tools

This file is the standing brief for any AI assistant working in this repo.
Read it fully before writing or changing code.

## What this project is

A take-home assignment for a Tech Intern role, built around a made-up D2C coffee
brand, **Daily Brew** (cold brew, beans, instant coffee, sold online in India).

Scope we chose:

| Part | Status | Summary |
|---|---|---|
| **Part B** (mandatory) | In scope | Make the "Brew Buddy" support assistant cheaper without making answers worse, and prove it with measured numbers against the given baseline. |
| **Part C** | In scope | "Where is my order?" internal tool for the support team: search, suggested replies, flags. |
| Part A | **Out of scope** | Do not build the product page. |
| Bonus | Only if time allows | Dubai market config (B), LLM-as-judge (B), SQLite (C, we use it by default). |

The graders care most about: it runs, honest numbers, understanding of the code,
and how well the AI's work was checked. **Small and correct beats big and shaky.**

## Tech stack

- **Python 3.11+** for everything. No Node build step.
- **LLM provider:** Groq. Small model = `openai/gpt-oss-20b`, big model = `openai/gpt-oss-120b`
  (the Llama models are not available on the free tier). `reasoning_effort=low` for every call,
  baseline and ours. Groq SDK retries are off (`max_retries=0`) so rate-limit waits are logged.
  Free tier limit: 100 requests/day on the big model, so don't re-run evals casually.
  Model names live in `.env`, never hard-coded
  in logic.
- **Retrieval:** BM25 via `rank_bm25`, plus a small hand-written synonym/Hinglish map.
- **Part C:** SQLite (stdlib `sqlite3`) + FastAPI + one static HTML page with vanilla JS.
- **Config:** `.env` for secrets and model names, YAML for market config (bonus).

## Repository layout

```
CLAUDE.md            this file
README.md            run instructions, results table, next steps
AI_NOTES.md          AI mistakes caught + one decision made against the AI
.env.example         required env vars (no real keys)
requirements.txt

baseline.py          starter code from the PDF — logic must stay as given
llm.py               shared call_llm(): returns (text, input_tokens, output_tokens)
brew_buddy.py        our optimized version (cache -> rules -> retrieval -> router -> LLM)
retrieval.py         KB loading/parsing, light stemming + BM25 search
hinglish.py          general Hinglish -> English word list (tuned on dev set only)
router.py            intent rules (order status, off-topic, medical) + model routing
tests/               router tests (order-status rule stays narrow, etc.)
run_eval.py          runs baseline and ours, writes results JSON + metrics table
pricing.py           model prices per 1M tokens + INR rate, cost formula

kb/                  one file per KB entry (kb-001.md ... kb-0NN.md)
eval/
  questions.txt      15 eval questions (one per line)
  expected.md        one line per question: what a good answer contains
  dev_set.csv        separate tuning questions (never used for final scores)
  scores.md          hand scoring (good/bad) for each version
results_baseline.json  baseline output (path kept exactly as in the PDF)
results_mine.json      our output
results/metrics.md     generated comparison table

markets/             (bonus) in.yaml, ae.yaml — per-country config

support_tool/        Part C
  db.py              schema, indexes, CSV -> SQLite loader
  queries.py         search / tickets / flags logic (pure functions, testable)
  replies.py         status -> suggested reply templates
  app.py             FastAPI app + JSON endpoints
  static/index.html  the single support page
data/
  orders.csv         ~1,000 rows (original 4 sample rows preserved)
  tickets.csv
scripts/
  generate_data.py   seeded generator that grows orders.csv / tickets.csv

docs/                PLAN.md, ARCHITECTURE.md
ai-logs/             raw exported AI session transcripts
```

## How to run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # then add GROQ_API_KEY

# Part B
python scripts/run_all.py baseline   # -> results_baseline.json (honest latency, rate-limit waits logged)
python scripts/run_all.py full       # -> results_mine.json
python scripts/run_all.py retrieval_only      # ablation rows (optional)
python scripts/run_all.py retrieval_routing
python run_eval.py            # -> results/metrics.md (table for README)

# Part C
python scripts/generate_data.py      # grows data/orders.csv + tickets.csv (seeded)
python -m support_tool.db            # builds data/support.db with indexes
python -m uvicorn support_tool.app:app --reload   # open http://127.0.0.1:8000
```

## Conventions

- Small, readable functions with type hints and a one-line docstring. No clever one-liners.
- Pure logic (retrieval, routing, queries, reply templates) is separated from I/O
  (API calls, DB connection, HTTP) so it can be tested without network access.
- Every LLM call goes through `llm.call_llm()` and must return
  `(answer_text, input_tokens, output_tokens)` using the **provider's reported usage**,
  never an estimate.
- All randomness is seeded (`random.seed(42)`) so data and results are reproducible.
- Dates are ISO 8601 (`2026-11-20T10:12:00`). "Now" for flags is a configurable
  `AS_OF` value, not `datetime.now()` hard-coded inside logic.
- Phone numbers are normalized to the last 10 digits before lookup; order IDs and
  AWBs are matched case-insensitively.
- Keep dependencies minimal. Ask before adding a new package.

## Rules — what NOT to do

1. **Do not change `baseline.py`'s logic.** The only allowed change is importing
   `call_llm` from `llm.py` (the stub in the PDF). It must keep sending the
   whole KB with the big model — it is the control group.
2. **Never fabricate or "estimate" metrics.** Token counts come from API responses;
   latency is measured; costs use the formula in `pricing.py`. If a run fails, say so.
3. **Never commit secrets.** Only `.env.example` is committed; `.env` is git-ignored.
4. **Do not alter the 4 original sample orders or 2 sample tickets** in the CSVs.
   New rows are appended. `shipped_at` is an added last column; the original columns
   and their order stay as given.
5. **Do not give medical advice** in any prompt, rule or template. Medical questions
   redirect to a doctor (KB entry kb-003).
6. **Do not write the 2 Hinglish eval questions reserved for the author** (questions 14–15,
   appended to `eval/questions.txt` by the author). Do not mark answers good/bad on the author's behalf.
7. Do not build Part A. Do not add features beyond the PDF without asking.
8. **No full-KB fallback** in the optimized version. Off-topic → fixed reply; everything else
   → top 3 entries at most.
9. **Never tune on the test set.** Synonym map, stopwords and thresholds are tuned on
   `eval/dev_set.csv` only; `eval/questions.txt` is for final measurement.
10. **temperature=0** on every LLM call.
11. Keep total API spend well under ₹200 — prefer the small model when testing,
   and don't loop the eval unnecessarily.

## Key assumptions (also documented in README)

- `shipped_at` is added to `orders.csv` because the original schema has no ship date,
  which the "shipped more than 7 days ago" flag needs. It is empty for `packed` orders.
- The KB is small (~20 entries), so retrieval savings are real but modest; we report
  them honestly rather than inflating the KB.
