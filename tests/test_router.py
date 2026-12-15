"""Run: python -m pytest tests -q   (or: python tests/test_router.py)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from router import is_order_status, is_medical, route  # noqa: E402
from retrieval import Retriever, load_entries  # noqa: E402

R = Retriever(load_entries())

SHOULD_HANDOVER = [
    "Where is my order?", "where's my order", "My order has not arrived yet",
    "I still haven't received my parcel", "mera order nahi aaya", "Track my order please",
    "Nothing has come yet and I paid last week",
]
MUST_GO_TO_LLM = [  # info questions that mention orders/delivery but are NOT status requests
    "How long does delivery take?", "How long does delivery take to Pune?",
    "My bottles arrived leaking, what do I do?", "Can I cancel my order after it has shipped?",
    "Is delivery free above 499?", "When do orders ship?",
]


def test_order_status_rule_is_narrow():
    for q in SHOULD_HANDOVER:
        assert is_order_status(q), q
    for q in MUST_GO_TO_LLM:
        assert not is_order_status(q), q
        assert route(q, R, 5.0).kind == "llm", q


def test_off_topic_and_medical():
    # Known trade-off: an off-topic question sharing a KB word (e.g. "India" in kb-012) goes to
    # the LLM with top-3 entries instead of the fixed reply. Costs a few tokens; the prompt still
    # makes the model decline. Loosening the rule would wrongly refuse real questions.
    assert route("Who is the prime minister of India?", R, 5.0).kind == "llm"
    assert route("What's the weather in Delhi?", R, 5.0).kind == "off_topic"
    assert route("Tell me a joke about cricket", R, 5.0).kind == "off_topic"
    rt = route("Can I drink cold brew with blood pressure medicine?", R, 5.0)
    assert is_medical("Can I drink cold brew with blood pressure medicine?")
    assert rt.model == "big" and rt.entries[0].id == "kb-003"


if __name__ == "__main__":
    test_order_status_rule_is_narrow(); test_off_topic_and_medical(); print("all router tests passed")
