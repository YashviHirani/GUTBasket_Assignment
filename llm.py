"""Shared LLM client. Every model call in this repo goes through call_llm()."""
import os
import sys
import time

from dotenv import load_dotenv
from groq import Groq, RateLimitError, APIConnectionError

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

SMALL_MODEL = os.getenv("SMALL_MODEL", "openai/gpt-oss-20b")
BIG_MODEL = os.getenv("BIG_MODEL", "openai/gpt-oss-120b")
# gpt-oss models are reasoning models: hidden reasoning tokens are billed as output tokens.
# "low" keeps them small; the SAME value is used for baseline and ours (fair comparison).
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "low")

_client = None

# Rate-limit waits inside the last call_llm() call, so callers can report pure API latency.
LAST_CALL = {"retries": 0, "wait_s": 0.0}


def _get_client() -> Groq:
    """Create the Groq client lazily so importing this module never needs a key."""
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not set. Copy .env.example to .env and add your key.")
        _client = Groq(api_key=api_key, max_retries=0)  
    return _client


def call_llm(system: str, user: str, model: str | None = None, max_retries: int = 3):
    """Call the chat model. Returns (answer_text, input_tokens, output_tokens).

    Token counts come from the provider's reported usage, never estimates.
    Defaults to BIG_MODEL so baseline.py keeps its original behaviour.
    """
    model = model or BIG_MODEL
    LAST_CALL.update(retries=0, wait_s=0.0)
    for attempt in range(max_retries + 1):
        try:
            resp = _get_client().chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0,  # deterministic-ish output for a fair comparison
                reasoning_effort=REASONING_EFFORT,
            )
            usage = resp.usage
            return resp.choices[0].message.content, usage.prompt_tokens, usage.completion_tokens
        except (RateLimitError, APIConnectionError):
            if attempt == max_retries:
                raise
            wait = 2 ** attempt * 5  # free tier rate limits: back off 5s, 10s, 20s
            print(f"[llm] rate-limited on {model}, waiting {wait}s", file=sys.stderr)
            LAST_CALL["retries"] += 1
            LAST_CALL["wait_s"] += wait
            time.sleep(wait)
