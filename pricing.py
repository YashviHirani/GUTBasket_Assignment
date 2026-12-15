"""Model prices and the cost formula. Cost is computed PER QUESTION, then averaged."""
import os

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# USD per 1M tokens, Groq on-demand, from console.groq.com/docs/models (checked 2026-12-15).
PRICES_USD_PER_M = {
    "openai/gpt-oss-120b": {"in": 0.33, "out": 0.71},
    "openai/gpt-oss-20b": {"in": 0.17, "out": 0.36},
}
# Approximate rate; set USD_INR in .env to today's rate. Savings % do not depend on it.
USD_INR = float(os.getenv("USD_INR") or "95.0")


def cost_inr(model: str | None, input_tokens: int, output_tokens: int) -> float:
    """₹ cost of one question. Rule/cached answers (model None) cost 0."""
    if not model:
        return 0.0
    p = PRICES_USD_PER_M[model]
    usd = input_tokens * p["in"] / 1e6 + output_tokens * p["out"] / 1e6
    return usd * USD_INR
