# Progress

## Part B — Brew Buddy (done 2026-12-15: run 2 / v2 = 12/15, equal to baseline, ₹12.27 vs ₹44.02)

### Done
- KB: 18 entries (`kb/`); test set: 15 questions (`eval/questions.txt`, 2 Hinglish by author);
  expected answers (`eval/expected.md`); separate dev set: 27 questions (`eval/dev_set.csv`).
- Baseline run (PDF code unchanged, `gpt-oss-120b`, whole KB): `results_baseline.json`. Score **12/15**.
- Ours, run 1 / prompt v1: **11/15**, ₹10.16 vs ₹44.02 per 1,000 questions (~77% cheaper).
  Frozen in `results/run1_v1/` (results, scores, side-by-side answers, v1 code). Do not edit.
- Ablation rows: retrieval only ₹15.17, + routing ₹13.11 (latency of the routing row is from
  an early run inflated by hidden SDK rate-limit retries — re-run to fix).
- Prompt v2 is in `brew_buddy.py` (keeps the 4 baseline rules word for word; adds: include every
  relevant fact, health = only "consult a doctor" + KB facts, never promise actions it can't take).
- README has both runs + the note that v2 was revised after seeing run 1's test failures.
- Router tests: `python tests/test_router.py` (no API needed).

### Pending
1. **Run 2 (v2):** blocked by Groq free tier (100 requests/day on `gpt-oss-120b`).
   When it has refilled (or after upgrading to Dev tier):
   ```bash
   source .venv/bin/activate
   python scripts/run_all.py full 4      # overwrites results_mine.json with v2 (v1 is safe in results/run1_v1/)
   python run_eval.py                    # regenerates eval/answers_side_by_side.md (v2) + table
   ```
   Then fill the `mine` column of `eval/scores.csv` (baseline marks are kept) and run
   `python run_eval.py` again. Update the run 2 row in README.
2. Optional: `python scripts/run_all.py retrieval_routing 4` to fix that ablation row's latency.
3. Do NOT switch models for v2 (baseline and v1 used `gpt-oss-120b`; comparison must stay fair).
4. Bonus left: Dubai/second-country config paragraph; LLM-as-judge.
5. `AI_NOTES.md`: entry 1 done; candidates for 2–3: hidden SDK retries inflating latency;
   assumed Llama models were on the free tier; v1 "be concise" prompt dropped facts.

## Part C — "Where is my order?" tool (done 2026-12-15, verified on author's Mac)
- Author ran all 6 manual test cases (2 best / 2 average / 2 worst) in the browser: passed.
- Fixed after first Mac run: shared SQLite connection across threads crashed the server on
  parallel requests → one connection per request (`get_db()` in app.py). See AI_NOTES #2.
- Data: `scripts/generate_data.py` (seed 42) → 1,000 orders / 150 tickets; PDF samples unchanged;
  `shipped_at` added as last column. Same files on any machine (checked by md5).
- SQLite + indexes (`support_tool/db.py`), queries (`queries.py`), reply templates (`replies.py`),
  FastAPI (`app.py`), page (`static/index.html`). Tests: `python tests/test_support.py`.
- 1 lakh benchmark: `python scripts/bench_search.py` (0.02 ms indexed vs ~5–7 ms scan).
- Checked in a browser: no console errors; no sideways scroll at 375 px.
- Bugs caught by tests/checks while building (candidates for AI_NOTES): generator gave extra
  orders to the PDF sample customers (broke the T502 refund scenario); order IDs went below
  DB10000; generator used whole days but the flag uses exact hours (too many late orders);
  mobile page overflowed (CSS grid min-width).
- Note: if `data/support.db` / `support.db-journal` exist from a failed build in Claude's sandbox,
  just run `python -m support_tool.db` (it rebuilds) or delete both files. They're git-ignored.
