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

### 3. _TBD_
- **What the AI did:**
- **How I caught it:**
- **Fix:**
- **Log reference:**

## 1 decision I made against the AI's suggestion

### _TBD_
- **AI suggested:**
- **I chose instead:**
- **Why:**

<!-- Candidate already on record: the AI proposed choosing between adding a
shipped_at column or using created_at as a proxy; I specified exactly how to add it
(last column, original rows untouched, realistic values for the samples). Decide later
whether this or a stronger example goes here. -->
