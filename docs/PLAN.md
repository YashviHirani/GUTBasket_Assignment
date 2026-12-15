# Implementation plan

Source of truth: `Tech_Intern_Take-home_Assignment.pdf`. Chosen scope: **Part B + Part C**.

## Deliverables checklist (from the PDF)

- [ ] GitHub repo (public or shared)
- [ ] 5-minute Loom: demo, Part B results table, one AI mistake that was caught
- [ ] `CLAUDE.md` at repo root
- [ ] `/ai-logs` with raw AI session transcripts
- [ ] `AI_NOTES.md`: 3 AI mistakes + how caught/fixed; 1 decision made against the AI
- [ ] `README.md`: run in < 5 min, results, what's next with another week
- [ ] `.env.example`, no keys in repo, total spend well under ₹200

## Part B — Brew Buddy

| Step | Task | Output |
|---|---|---|
| 1 | 5 given KB entries + 12–15 new ones (brewing, storage, caffeine, products, offers, orders) | `kb/kb-001.md` … |
| 2 | Copy baseline verbatim; implement `call_llm` in `llm.py` (Groq, big model); run it | `baseline.py`, `results_baseline.json` |
| 3 | 15 eval questions incl. 1–2 medical, 1 off-topic, 1 angry, 2 Hinglish, 1 unanswerable; one-line expected answer each. **2 questions written by the author.** | `eval/questions.txt`, `eval/expected.md` |
| 4 | Optimized version (techniques below) | `brew_buddy.py`, `retrieval.py`, `router.py` |
| 5 | Run both, hand-score, build table with cost formula | `results/metrics.md`, `eval/scores.md`, README table |
| Bonus | Dubai/second-country config; LLM-as-judge | `markets/*.yaml`, `judge.py` |

### Techniques (primary = Retrieval)

1. **Retrieval (primary, required "pick one").** BM25 top-k (k=3) over KB entries, with a
   score threshold. *Why:* the baseline's cost is dominated by input tokens (whole KB in
   every call); retrieval cuts that directly while keeping the same grounding rule.
   Hinglish handled by a small synonym map (e.g. `kitne din` → `how long days`, `chalega` → `last`).
2. **Skip the LLM for order status.** Keyword/regex intent → fixed handover message asking
   for the order number. Zero tokens. Angry + order → empathetic fixed variant.
3. **Model routing.** Small model by default; big model when retrieval confidence is low,
   the message is angry, or it's a medical/sensitive question.
4. **Cache (bonus).** Normalized question → answer, in-memory/JSON file.

### Quality safeguards (non-negotiable: cheaper must not mean worse)

1. **No full-KB fallback (author's decision).** Clearly off-topic questions (no overlap with
   KB vocabulary) get a fixed polite reply with zero tokens. On-topic questions with weak
   scores still get only the top 3 entries; the prompt makes the model say "not sure, I'll
   connect you to support" if the answer isn't there. A low score alone is NOT treated as
   off-topic, because Hinglish/paraphrased questions also score low (see `docs/bm25_report_raw.md`).
2. **Safety entry pinned:** any health-related question always gets kb-003 in context.
3. **Hinglish bridging:** synonym map so `kitne din chalega` reaches the storage entry;
   Hinglish questions route to the big model.
4. **Narrow skip rule:** only clear order-status messages ("where is my order", "not arrived")
   skip the LLM. Info questions like "how long does delivery take?" still go to the LLM.
5. **Conservative routing:** small model only for simple, high-confidence factual questions.
   Medical, angry, off-topic, unanswerable, Hinglish, low-confidence → big model.
6. **Same prompt rules as baseline:** KB-only answers, "not sure + offer support" fallback,
   no medical advice.
7. **Retrieval hit rate:** `expected.md` lists the KB ids each question should retrieve;
   we report hit rate so failures are traceable to retrieval vs. generation.
8. **Acceptance gate:** good answers (ours) ≥ good answers (baseline), checked per question.
   Any regression is fixed (routing/retrieval) or reported honestly in the README.

9. **Dev/test separation.** Synonym map, stopwords and thresholds are tuned only on
   `eval/dev_set.csv` (separate Hinglish, off-topic and unanswerable questions). The 15 test
   questions are used for the final measurement, so the map is not fitted to the test set.
10. **Thresholds from data.** No threshold is chosen before looking at real BM25 scores
    on the real KB (`scripts/bm25_report.py`).
11. **temperature=0 for every call** (baseline and ours) for consistent, comparable answers.

### Measurement

- Same 15 questions, same provider, real token usage from API responses.
- Cost is computed **per question first, then averaged**, because routes mix models and
  zero-cost replies:
  `cost_q (₹) = (in_q × price_in[model_q] + out_q × price_out[model_q]) / 1e6 × USD_INR` (0 for rule/cache),
  `cost per 1,000 (₹) = 1000 × mean(cost_q)`. Prices and FX rate
  recorded with the date they were checked.
- Latency = wall-clock per question, averaged.
- Good answers: hand-scored against `eval/expected.md`; LLM-judge as bonus.
- Ablation rows: baseline → +retrieval → +routing → +skip/cache, so each technique's
  effect is visible.
- Cache is **off** during the main eval (otherwise repeated runs look artificially cheap);
  reported separately.

## Part C — "Where is my order?" tool

| # | Requirement | How |
|---|---|---|
| Data | Grow `orders.csv` to ~1,000 rows | `scripts/generate_data.py`, seed 42; keep 4 sample rows unchanged; add `shipped_at` as last column (filled for the 4 samples too); status consistent with dates; repeat customers; ~150 tickets incl. some customers with >1 open ticket |
| 1 | Search by phone / order ID / AWB, all customer's orders newest first | Normalize input → resolve to `customer_phone` → `ORDER BY created_at DESC` |
| 2 | Open tickets → latest order + suggested reply by status, editable | Template per status (packed / shipped / delivered / returned / no order found) in a `<textarea>`; "Copy" button |
| 3 | Flags: shipped > 7 days ago & not delivered; customers with > 1 open ticket | SQL using `shipped_at` and configurable `AS_OF`; highlighted rows + a Flags panel |
| 4 | Simple web page | FastAPI JSON endpoints + one static HTML page |
| 5 | README: 1 lakh orders — still fast? | B-tree indexes on `customer_phone`, `awb`, `(customer_phone, created_at)`; `order_id` PK; show `EXPLAIN QUERY PLAN` and a timed run on a 100k generated set |

### Assumption to document
`shipped_at` did not exist in the given schema. It's appended as the last column so the
"shipped > 7 days" flag uses the actual ship date, not `created_at`.

## Schedule (today)

1. Docs + skeletons (this file, CLAUDE.md, README, AI_NOTES) ✅ in progress
2. KB entries + eval questions/expected (author reviews; writes 2 questions)
3. `llm.py` + baseline run
4. Optimized pipeline + eval + hand scoring + table
5. Part C: data generator → DB → endpoints → page → flags → perf note
6. README results/assumptions/next steps; AI_NOTES from real incidents; export logs
7. Author records Loom
