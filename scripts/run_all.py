"""Run one version on the 15 test questions with honest latency.

Calls the UNCHANGED baseline.answer() / brew_buddy.answer(). Adds a pause BETWEEN questions
(outside the timed part) so free-tier rate limits don't inflate latency, and records any
rate-limit wait that still happens (wait_s) so it can be reported separately.

Progress is saved after every question (results/.partial_<version>.json). If a run stops
(e.g. the free tier's daily request limit), run the same command again: it resumes and skips
questions already answered.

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
    partial_path = f"results/.partial_{version}.json"
    results = json.load(open(partial_path, encoding="utf-8")) if os.path.exists(partial_path) else []
    done = {r["question"] for r in results}
    if done:
        print(f"resuming: {len(done)}/{len(questions)} already answered")
    for q in questions:
        if q in done:
            continue
        llm.LAST_CALL.update(retries=0, wait_s=0.0)
        try:
            r = run(q)
        except Exception as e:  # e.g. daily request limit reached: keep what we have
            print(f"stopped at question {len(results) + 1}/{len(questions)}: {type(e).__name__}: {str(e)[:160]}")
            print(f"progress saved to {partial_path}; run the same command again later to resume.")
            sys.exit(1)
        r["rate_limit_wait_s"] = llm.LAST_CALL["wait_s"]
        r["api_latency_s"] = round(r["latency_s"] - llm.LAST_CALL["wait_s"], 2)
        results.append(r)
        json.dump(results, open(partial_path, "w"), indent=2, ensure_ascii=False)
        time.sleep(pause)
    results.sort(key=lambda r: questions.index(r["question"]))
    json.dump(results, open(OUT[version], "w"), indent=2, ensure_ascii=False)
    try:
        os.remove(partial_path)
    except OSError:
        pass
    waits = sum(r["rate_limit_wait_s"] for r in results)
    print(f"done: {version} -> {OUT[version]} | rate-limit waits: {waits:.0f}s")
