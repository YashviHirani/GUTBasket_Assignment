"""Shared LLM client. Every model call in this repo goes through call_llm()."""
import os
import time

from dotenv import load_dotenv
from groq import Groq, RateLimitError, APIConnectionError

load_dotenv()

SMALL_MODEL = os.getenv("SMALL_MODEL", "llama-3.1-8b-instant")
BIG_MODEL = os.getenv("BIG_MODEL", "llama-3.3-70b-versatile")

_client = None


def _get_client() -> Groq:
    """Create the Groq client lazily so importing this module never needs a key."""
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not set. Copy .env.example to .env and add your key.")
        _client = Groq(api_key=api_key)
    return _client


def call_llm(system: str, user: str, model: str | None = None, max_retries: int = 3):
    """Call the chat model. Returns (answer_text, input_tokens, output_tokens).

    Token counts come from the provider's reported usage, never estimates.
    Defaults to BIG_MODEL so baseline.py keeps its original behaviour.
    """
    model = model or BIG_MODEL
    for attempt in range(max_retries + 1):
        try:
            resp = _get_client().chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0,  # deterministic-ish output for a fair comparison
            )
            usage = resp.usage
            return resp.choices[0].message.content, usage.prompt_tokens, usage.completion_tokens
        except (RateLimitError, APIConnectionError):
            if attempt == max_retries:
                raise
            time.sleep(2 ** attempt * 5)  # free tier rate limits: back off 5s, 10s, 20s
