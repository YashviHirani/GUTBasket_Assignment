# Architecture

## Part B — Brew Buddy request pipeline

```mermaid
flowchart TD
    Q[Customer question] --> C{Cache hit?}
    C -- yes --> CA[Cached answer<br/>0 tokens]
    C -- no --> R{Intent rules}
    R -- order status --> H[Fixed handover reply<br/>0 tokens]
    R -- other --> B[BM25 retrieval<br/>top 2–3 KB entries]
    B --> M{Model router}
    M -- simple, confident --> S[Small model<br/>llama-3.1-8b-instant]
    M -- low score / angry / medical --> L[Big model<br/>llama-3.3-70b-versatile]
    S --> A[Answer + metrics<br/>tokens, latency, route]
    L --> A
```

**Baseline (control):** `Q → whole KB in prompt → big model → answer`.

Every answer records: `route` (cache / rule / small / big), `kb_ids` retrieved,
`input_tokens`, `output_tokens`, `latency_s`, `model`.

### Modules

| Module | Responsibility | Depends on network? |
|---|---|---|
| `llm.py` | `call_llm(system, user, model)` → `(text, in_tok, out_tok)` | Yes |
| `retrieval.py` | Parse `kb/*.md`, build BM25 index, `search(q, k)` → entries + scores | No |
| `router.py` | `classify(q)` → intent; `choose_model(q, scores)` → small/big | No |
| `brew_buddy.py` | Orchestrates the pipeline above | Via `llm.py` |
| `pricing.py` | Price table + cost formula | No |
| `run_eval.py` | Runs both versions, writes results + metrics | Via above |

## Part C — "Where is my order?" tool

```mermaid
flowchart LR
    G[generate_data.py<br/>seed 42] --> CSV[orders.csv + tickets.csv<br/>+ shipped_at]
    CSV --> DB[(SQLite<br/>indexed)]
    DB --> API[FastAPI]
    API --> S[/api/search?q=/]
    API --> T[/api/tickets/open/]
    API --> F[/api/flags/]
    S & T & F --> UI[static/index.html]
```

### Schema

```sql
CREATE TABLE orders (
  order_id       TEXT PRIMARY KEY,
  customer_phone TEXT NOT NULL,
  customer_name  TEXT,
  created_at     TEXT NOT NULL,   -- ISO 8601
  status         TEXT NOT NULL,   -- packed | shipped | delivered | returned
  courier        TEXT,
  awb            TEXT,
  pincode        TEXT,
  items          TEXT,
  total          INTEGER,
  shipped_at     TEXT             -- added column; NULL when packed
);
CREATE INDEX idx_orders_phone_created ON orders(customer_phone, created_at DESC);
CREATE INDEX idx_orders_awb           ON orders(awb);
CREATE INDEX idx_orders_status_ship   ON orders(status, shipped_at);

CREATE TABLE tickets (
  ticket_id      TEXT PRIMARY KEY,
  customer_phone TEXT NOT NULL,
  created_at     TEXT NOT NULL,
  channel        TEXT,
  message        TEXT,
  status         TEXT NOT NULL    -- open | closed
);
CREATE INDEX idx_tickets_status_phone ON tickets(status, customer_phone);
```

### Endpoints

| Method | Path | Returns |
|---|---|---|
| GET | `/api/search?q=` | Detects phone / order ID / AWB → customer + all orders newest first, each with flags |
| GET | `/api/tickets/open` | Open tickets, each with customer's latest order, suggested reply, multi-ticket flag |
| GET | `/api/flags` | Late shipments (shipped > 7 days before `AS_OF`, not delivered) and customers with > 1 open ticket |
| GET | `/` | Static support page |

### Search input detection

| Input looks like | Rule | Lookup |
|---|---|---|
| Phone | 10+ digits after stripping `+91`, spaces, dashes | last 10 digits → `customer_phone` |
| Order ID | starts with `DB` + digits (case-insensitive) | `order_id` → its `customer_phone` |
| AWB | courier prefix + digits (e.g. `DL`, `BD`) | `awb` → its `customer_phone` |
