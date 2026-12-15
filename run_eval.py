"""run_eval.py: build the comparison table from the results JSON files.

Cost is computed per question first (each answer priced with its own model; rule answers = ₹0),
then averaged. Good answers come from the author's hand scoring in eval/scores.csv.

Outputs:
  results/metrics.md              the results table + routing + retrieval hit rate
  eval/answers_side_by_side.md    baseline vs ours, per question, for hand scoring
  eval/scores.csv                 created as a blank template if missing (author fills it)
"""
import csv
import json
import os
from collections import Counter

from llm import BIG_MODEL
from pricing import PRICES_USD_PER_M, USD_INR, cost_inr

EXPECTED_KB = ["kb-002", "kb-001", "kb-003", "kb-004", "kb-003", None, "kb-004", None,
               "kb-005", "kb-011", "kb-013", "kb-004", "kb-015", "kb-001", "kb-003"]

RUNS = [  # (label, results file, (scores file, column) or None)
    ("Baseline (whole KB, big model)", "results_baseline.json", ("eval/scores.csv", "baseline")),
    ("+ Retrieval only (top-3, big model)", "results/results_retrieval_only.json", None),
    ("+ Retrieval + routing", "results/results_retrieval_routing.json", None),
    ("Mine v1 — run 1 (prompt v1)", "results/run1_v1/results_mine.json", ("results/run1_v1/scores.csv", "mine")),
    ("Mine v2 — run 2 (prompt v2, revised after run 1)", "results_mine.json", ("eval/scores.csv", "mine")),
]


def load(path):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None


def per_question_cost(r):
    model = r.get("model", BIG_MODEL) if "route" in r else BIG_MODEL  # baseline has no route field
    return cost_inr(model, r["input_tokens"], r["output_tokens"])


def count_good(path, col):
    """Number of 'good' marks in a column, or None if the column isn't fully scored."""
    if not os.path.exists(path):
        return None
    vals = [x[col].strip().lower() for x in csv.DictReader(open(path, encoding="utf-8"))]
    return None if any(v not in ("good", "bad") for v in vals) else sum(v == "good" for v in vals)


def write_scores_template(baseline, mine):
    if os.path.exists("eval/scores.csv"):
        return
    with open("eval/scores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "baseline", "mine", "notes"])
        for i, (b, m) in enumerate(zip(baseline, mine), 1):
            w.writerow([i, b["question"], "", "", ""])


def write_side_by_side(baseline, mine):
    lines = ["# Baseline vs ours — answers side by side\n",
             "Score each answer good/bad against `eval/expected.md`, in `eval/scores.csv`.\n"]
    for i, (b, m) in enumerate(zip(baseline, mine), 1):
        lines += [f"## {i}. {b['question']}\n",
                  f"**Baseline** ({b['input_tokens']} in / {b['output_tokens']} out):\n\n> " + b["answer"].replace("\n", "\n> ") + "\n",
                  f"**Ours** — route `{m['route']}`, KB {m['kb_ids']} ({m['input_tokens']} in / {m['output_tokens']} out):\n\n> " + m["answer"].replace("\n", "\n> ") + "\n"]
    open("eval/answers_side_by_side.md", "w", encoding="utf-8").write("\n".join(lines))


def main():
    os.makedirs("results", exist_ok=True)
    out = ["# Results\n",
           "| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |",
           "|---|---|---|---|---|---|"]
    data = {}
    total_waits = []
    for label, path, scored in RUNS:
        res = load(path)
        if not res:
            continue
        data[path] = res
        n = len(res)
        avg_in = sum(r["input_tokens"] for r in res) / n
        avg_out = sum(r["output_tokens"] for r in res) / n
        per_1000 = 1000 * sum(per_question_cost(r) for r in res) / n
        lat = sum(r.get("api_latency_s", r["latency_s"]) for r in res) / n
        waits = sum(r.get("rate_limit_wait_s", 0) for r in res)
        good = count_good(*scored) if scored else None
        good_s = (str(good) if good is not None else "_to score_") if scored else "—"
        out.append(f"| {label} | {avg_in:.0f} | {avg_out:.0f} | {per_1000:.2f} | {lat:.2f} | {good_s} |")
        total_waits.append(f"{label}: {waits:.0f}s")

    out += ["", "**Cost formula (per question, then averaged):**", "",
            "`cost_q (₹) = (input_tokens × price_in + output_tokens × price_out) / 1,000,000 × USD_INR`; rule answers = ₹0.  ",
            "`cost per 1,000 (₹) = 1000 × mean(cost_q)`", "",
            f"Prices (USD / 1M tokens, Groq, checked 2026-12-15): " +
            "; ".join(f"`{m}` in {p['in']} / out {p['out']}" for m, p in PRICES_USD_PER_M.items()) +
            f". USD_INR = {USD_INR}. Output tokens include the models' hidden reasoning tokens (billed).",
            "", "**Latency** = API time per question, excluding free-tier rate-limit waits "
            "(runs via `scripts/run_all.py`, with a pause between questions). Rate-limit waits "
            "that still happened: " + ", ".join(total_waits) + ". Rule-based answers take ~0 s."]

    mine = data.get("results_mine.json")
    if mine:
        routes = Counter(r["route"] for r in mine)
        hits = [(e in r["kb_ids"]) if r["route"].startswith("llm") else True
                for r, e in zip(mine, EXPECTED_KB) if e]
        out += ["", "## Routing (ours, 15 test questions)", "",
                ", ".join(f"{k}: {v}" for k, v in sorted(routes.items())), "",
                f"Retrieval hit rate (expected KB entry sent to the model, or handled by a rule): "
                f"**{sum(hits)}/{len(hits)}** answerable questions."]
    open("results/metrics.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
    base = data.get("results_baseline.json")
    if base and mine:
        write_side_by_side(base, mine)
        write_scores_template(base, mine)
    print("\n".join(out))


if __name__ == "__main__":
    main()
