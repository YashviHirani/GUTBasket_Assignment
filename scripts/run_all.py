"""Run one version on the 15 test questions with honest latency.

Calls the UNCHANGED baseline.answer() / brew_buddy.answer(). Adds a pause BETWEEN questions
(outside the timed part) so free-tier rate limits don't inflate latency, and records any
rate-limit wait that still happens (wait_s) so it can be reported separately.

Usage: python scripts/run_all.py baseline|full|retrieval_only|retrieval_routing [pause_s]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import llm  # noqa: E402

OUT = {"baseline": "results_baseline.json", "full": "results_mine.json",
       "retrieval_only": "results/results_retrieval_only.json",
       "retrieval_routing": "results/results_retrieval_routing.json"}

if __name__ == "__main__":
    version = sys.argv[1]
    pause = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    if version == "baseline":
        import baseline
        run = baseline.answer
    else:
        import brew_buddy
        run = lambda q: brew_buddy.answer(q, mode=version)  # noqa: E731
    os.makedirs("results", exist_ok=True)
    results = []
    for q in questions:
        llm.LAST_CALL.update(retries=0, wait_s=0.0)
        r = run(q)
        r["rate_limit_wait_s"] = llm.LAST_CALL["wait_s"]
        r["api_latency_s"] = round(r["latency_s"] - llm.LAST_CALL["wait_s"], 2)
        results.append(r)
        time.sleep(pause)
    json.dump(results, open(OUT[version], "w"), indent=2, ensure_ascii=False)
    waits = sum(r["rate_limit_wait_s"] for r in results)
    print(f"done: {version} -> {OUT[version]} | rate-limit waits: {waits:.0f}s")
