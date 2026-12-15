"""brew_buddy.py: our optimized Brew Buddy. Builds on baseline.py's prompt rules.

Pipeline: (cache) -> rules (order status / off-topic) -> BM25 top-3 -> model router -> LLM.
Modes (for ablation rows in the results table):
  full               everything above (default)
  retrieval_only     top-3 retrieval, always big model, no rules
  retrieval_routing  top-3 retrieval + small/big routing, no fixed-reply rules
"""
import json
import re
import sys
import time

from llm import BIG_MODEL, SMALL_MODEL, call_llm
from pricing import cost_inr
from retrieval import Retriever, load_entries
from router import Route, route

# Prompt v2 (run 2): revised after run 1's test-set failures (see README). v1 is in
# results/run1_v1/brew_buddy_v1.py. The first four rules are identical to baseline.py.
PROMPT_VERSION = "v2"

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.
Reply in the customer's style: English, or simple Hinglish if they wrote in Hinglish.
Keep it short, but include every relevant fact from the entries (numbers, time limits, conditions).
For health questions, only say to consult a doctor and state facts from the knowledge base.
Add no health guidance of your own (no "limit", "safe amount" or similar).
Never promise actions you cannot take (such as checking an order or a pin code); offer the
support team instead.
KNOWLEDGE BASE:
{kb}
"""

RETRIEVER = Retriever(load_entries())
_cache: dict[str, dict] = {}


def _cache_key(q: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", q.lower()))


def format_kb(entries) -> str:
    return "\n".join(f"id: {e.id}\ntopic: {e.topic}\ntext: {e.text}\n" for e in entries)


def answer(question: str, mode: str = "full", use_cache: bool = False) -> dict:
    start = time.time()
    if use_cache and _cache_key(question) in _cache:
        hit = dict(_cache[_cache_key(question)])
        hit.update(route="cache", model=None, input_tokens=0, output_tokens=0, cost_inr=0.0,
                   latency_s=round(time.time() - start, 2))
        return hit

    r: Route = route(question, RETRIEVER)
    if mode != "full" and r.kind != "llm":
        # ablation modes have no fixed-reply rules: answer with the LLM from top-3
        top = RETRIEVER.search(question, k=3)
        r = Route("llm", model="big", entries=[e for e, _ in top], scores=[s for _, s in top],
                  reasons=["rules disabled (ablation)"])
    if mode == "retrieval_only" and r.kind == "llm":
        r.model = "big"

    if r.kind != "llm":
        text, tok_in, tok_out, model = r.reply, 0, 0, None
    else:
        model = SMALL_MODEL if r.model == "small" else BIG_MODEL
        text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=format_kb(r.entries)), question, model=model)

    result = {
        "question": question, "answer": text,
        "input_tokens": tok_in, "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
        "route": r.kind if r.kind != "llm" else f"llm-{r.model}",
        "model": model, "kb_ids": [e.id for e in r.entries], "reasons": r.reasons,
        "cost_inr": round(cost_inr(model, tok_in, tok_out), 6),
    }
    if use_cache:
        _cache[_cache_key(question)] = result
    return result


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "full"
    out = "results_mine.json" if mode == "full" else f"results/results_{mode}.json"
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q, mode=mode) for q in questions]
    json.dump(results, open(out, "w"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions ->", out)
