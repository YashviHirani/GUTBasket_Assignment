# AI_NOTES

How I directed and checked the AI tool on this project. Every entry below is a real
incident from the session logs in `/ai-logs` — nothing reconstructed after the fact.

## 3 places the AI got something wrong or sub-optimal

### 1. Order-status rule missed "haven't received"
- **What the AI did:** Wrote the order-status patterns without "haven't / have not / didn't /
  did not", so "I still haven't received my parcel" was not treated as an order-status message.
- **How I caught it:** I noticed this message wasn't being caught as order status. After the
  fix I confirmed it now gets the fixed handover reply.
- **Impact if missed:** an unnecessary LLM call, and a possibly vague answer instead of the
  required "share your order number, handing you to support" (kb-004).
- **Fix:** Widened that one pattern, then re-checked that info questions like "How long does
  delivery take?" still go to the LLM (`tests/test_router.py`).
- **Log reference:** `ai-logs/01-planning-and-docs.md`

### 2. Support tool shared one database connection across threads (server crashed on my Mac)
- **What the AI did:** In `support_tool/app.py` it opened a single SQLite connection when the
  app started and reused it for every request. FastAPI runs plain `def` endpoints on a pool of
  worker threads, so two requests arriving together used the same connection at the same time.
- **How I caught it:** I ran the tool on my Mac. Search worked, but the "Open tickets" and
  "Flags" panels both showed "Error: Failed to fetch", and the browser console said
  `net::ERR_EMPTY_RESPONSE`. Restarting the server and opening a new window didn't help.
  The uvicorn log showed no request lines and no error for those two endpoints, which told us
  the server process was dying silently rather than returning an error.
- **Why it only failed sometimes:** the page loads tickets and flags *in parallel* as soon as
  it opens; search is a single request, so it never hit the shared connection twice. The AI's
  own tests and a Linux run passed (that SQLite build tolerated it), so the bug only showed up
  on my machine.
- **Diagnosis:** checked the database itself was healthy (`PRAGMA integrity_check` ok,
  1,000 orders / 150 tickets), then ran the same app and fired the two requests in parallel
  to confirm the code path; the shared connection was the remaining cause.
- **Fix:** one connection per request via a FastAPI dependency (`get_db()` opens a connection,
  the endpoint uses it, and it is closed afterwards). Re-tested with 30 parallel requests
  (tickets, flags, search) — all 200 — plus Send and both test suites. Also changed the run
  command to `python -m uvicorn ...` so the server always uses the project's `.venv`.
- **Lesson:** "works in the AI's tests" isn't the same as "works on the real machine";
  running it myself in a real browser is what exposed it.
- **Log reference:** `ai-logs/01-planning-and-docs.md`

### 3. "Be concise" prompt made the bot drop facts (run 1 scored worse than the baseline)
- **What the AI did:** In the optimized version's prompt (v1), the AI added "Be concise (2-4 short
  sentences)" to cut output tokens. The model then left out facts the knowledge base had:
  the 5-7 day refund timing (Q11), "ships in 1-2 business days" (Q12) and "refrigerate at
  2-6 °C" (Q14). Q12 also promised an action it can't take ("I'll check it for you"), and Q15
  added health guidance ("caffeine must be limited").
- **How I caught it:** I hand-scored every answer against `eval/expected.md`. Run 1 got
  **11/15 vs the baseline's 12/15** — cheaper, but worse, which breaks the goal of "cheaper
  without making answers worse". Retrieval had sent the right KB entry every time, so the
  problem was the prompt, not the search.
- **Fix:** Prompt v2 (only in `brew_buddy.py`; baseline untouched): include every relevant fact,
  for health questions only say "consult a doctor" + KB facts, never promise actions it can't
  take. Run 1 was kept unchanged in `results/run1_v1/`. Run 2 scored **12/15, equal to the
  baseline**, at ~72% lower cost. v2 was revised after seeing the test failures, which the
  README states openly. Q14 and Q15 are still not fully right in v2.
- **Log reference:** `ai-logs/01-planning-and-docs.md`

## 1 decision I made against the AI's suggestion

### No full knowledge base for low-confidence or off-topic questions
- **AI suggested:** When BM25 retrieval confidence is low, fall back to sending the *whole*
  knowledge base to the big model, to be safe on quality.
- **I chose instead:** Clearly off-topic questions get a fixed polite reply (no LLM call);
  every other question gets at most the top 3 KB entries, and the prompt makes the model say
  "not sure, I'll connect you to support" if the answer isn't there.
- **Why:** If the answer isn't in the KB, sending all of it can't help — it only adds cost,
  and the full-KB-plus-big-model path is exactly the baseline we were trying to beat. The AI
  agreed and added one refinement: a low score alone doesn't mean off-topic (Hinglish and
  reworded questions also score low), so the fixed reply is only used when there is no overlap
  with the KB and no coffee/order words.
- **Result:** Off-topic questions cost ₹0, no question sends more than 3 entries, and the
  final version matched the baseline's quality (12/15).
