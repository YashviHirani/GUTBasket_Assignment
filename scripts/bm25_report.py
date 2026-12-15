"""Show BM25 scores and routing for the DEV set (default) or the test set (--test).

Thresholds are chosen from the dev set only. Run --test once, for final reporting.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from retrieval import Retriever, load_entries  # noqa: E402
from router import route  # noqa: E402

TEST_EXPECTED = ["kb-002", "kb-001", "kb-003", "kb-004", "kb-003", "none", "kb-004", "none",
                 "kb-005", "kb-011", "kb-013", "kb-004", "kb-015", "kb-001", "kb-003"]


def report(rows, retriever, title, small_min_score=None):
    print(f"\n## {title}\n")
    print("| # | Type | Question | Expected | Top-3 (id: score) | Top1 correct | Hit@3 | Route |")
    print("|---|---|---|---|---|---|---|---|")
    for i, (q, exp, typ) in enumerate(rows, 1):
        top = retriever.search(q, k=3)
        r = route(q, retriever, small_min_score)
        sent_ids = [e.id for e in r.entries]
        if exp == "none":
            top1 = hit = "n/a"
        else:
            top1 = "yes" if top[0][0].id == exp else "no"
            hit = "yes" if exp in sent_ids else ("rule" if r.kind != "llm" else "**NO**")
        tops = ", ".join(f"{e.id}: {s}" for e, s in top)
        label = r.kind if r.kind != "llm" else f"llm-{r.model}"
        why = "; ".join(r.reasons)
        print(f"| {i} | {typ} | {q[:55]} | {exp} | {tops} | {top1} | {hit} | {label} ({why}) |")


if __name__ == "__main__":
    r = Retriever(load_entries())
    thr = float(sys.argv[sys.argv.index("--small") + 1]) if "--small" in sys.argv else None
    if "--test" in sys.argv:
        test = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
        report([(q, e, "test") for q, e in zip(test, TEST_EXPECTED)], r, "Test set (final measurement only)", thr)
    else:
        dev = [(row["question"], row["expected_kb"], row["type"])
               for row in csv.DictReader(open("eval/dev_set.csv", encoding="utf-8"))]
        report(dev, r, "Dev set (used for tuning)", thr)
