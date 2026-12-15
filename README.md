# Daily Brew — Tech Intern take-home

Scope: **Part B** (Brew Buddy: cheaper, same-or-better answers) + **Part C**
("Where is my order?" support tool).

> Status: work in progress. Sections marked _TBD_ are filled in after measurement.

## Run it in under 5 minutes

```bash
git clone <repo-url> && cd <repo>
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your GROQ_API_KEY (free at console.groq.com)
```

**Part B — Brew Buddy**
```bash
python baseline.py      # whole KB + big model  -> results_baseline.json
python brew_buddy.py    # optimized pipeline    -> results_mine.json
python run_eval.py      # metrics table         -> results/metrics.md
```

**Part C — Support tool**
```bash
python scripts/generate_data.py          # ~1,000 orders, seeded
python -m support_tool.db                # build data/support.db
uvicorn support_tool.app:app --reload    # http://127.0.0.1:8000
```

## Part B — Results

_TBD after running both versions on `eval/questions.txt`._

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---|---|---|---|---|
| Baseline | | | | | |
| Mine | | | | | |

**Cost formula**

```
cost_per_question (USD) = in_tokens × price_in_per_1M / 1e6 + out_tokens × price_out_per_1M / 1e6
cost per 1,000 (₹)       = 1000 × avg(cost_per_question) × USD_INR
```

Prices used (checked on _date_): _TBD_. Questions answered by a rule or cache cost ₹0.

**What I built and why**: _TBD_ (primary technique: retrieval, plus rule-based skip and model routing).

**Scoring method**: each answer marked good/bad by hand against `eval/expected.md`
(see `eval/scores.md`).

### Bonus — second country (Dubai)
_TBD_

## Part C — Support tool

_TBD: screenshots + feature list._

### Assumption: `shipped_at`
The given `orders.csv` has no ship date, but the flag "shipped more than 7 days ago and
still not delivered" needs one. I appended a `shipped_at` column as the **last** column.
All original columns, their order and the 4 sample rows are unchanged (the samples got
realistic `shipped_at` values; it's empty for `packed` orders). Using `created_at` as a
proxy would over-flag orders that were packed slowly but shipped recently.

### At 1 lakh orders, is search still fast?
_TBD (with `EXPLAIN QUERY PLAN` output and timing on a 100k-row DB)._

## What I'd do next with another week
_TBD_

## Repo guide
See `CLAUDE.md` (AI brief and conventions), `docs/PLAN.md`, `docs/ARCHITECTURE.md`,
`AI_NOTES.md`, `ai-logs/`.
