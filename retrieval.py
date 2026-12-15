"""KB loading and BM25 search. Pure functions, no network."""
import glob
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from hinglish import HINGLISH_MAP

HINGLISH_FILLERS = {
    "hai", "hain", "ho", "hoon", "hu", "ke", "ki", "ka", "ko", "se", "pe", "par", "mein", "main",
    "mera", "meri", "mere", "mujhe", "koi", "ek", "aur", "bhi", "toh", "hota", "hoti", "kar",
}

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "be", "to", "of", "in", "on", "for", "and", "or",
    "it", "my", "your", "our", "i", "me", "you", "we", "do", "does", "can", "how", "what",
    "there", "any", "this", "that", "with", "at", "by", "from", "if", "has", "have", "about",
    "write", "please", "tell", "today", "some", "so", "just", "am", "im", "s", "t",
} | HINGLISH_FILLERS

SUFFIXES = ("ing", "ed", "es", "s", "e", "y")


def stem(word: str) -> str:
    """Very light stemmer: strip one common suffix (leaking -> leak, delivery -> deliver)."""
    for suf in SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[: -len(suf)]
    return word


def raw_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def tokenize(text: str, expand_hinglish: bool = False) -> list[str]:
    """Lowercase, (optionally) expand Hinglish words, drop stopwords, light-stem."""
    words = raw_words(text)
    if expand_hinglish:
        expanded = []
        for w in words:
            expanded.extend(HINGLISH_MAP[w].split() if w in HINGLISH_MAP else [w])
        words = expanded
    return [stem(w) for w in words if w not in STOPWORDS]


def hinglish_hits(text: str) -> int:
    """How many words are Hinglish (content words from the map + common fillers)."""
    return sum(1 for w in raw_words(text) if w in HINGLISH_MAP or w in HINGLISH_FILLERS)


@dataclass
class KBEntry:
    id: str
    topic: str
    text: str


def load_entries(kb_dir: str = "kb") -> list[KBEntry]:
    """Parse kb/*.md files of the form 'id: ...\\ntopic: ...\\ntext: ...'."""
    entries = []
    for path in sorted(glob.glob(f"{kb_dir}/*")):
        fields = {}
        for line in open(path, encoding="utf-8"):
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip()
        entries.append(KBEntry(fields["id"], fields["topic"], fields["text"]))
    return entries


class Retriever:
    def __init__(self, entries: list[KBEntry]):
        self.entries = entries
        self.by_id = {e.id: e for e in entries}
        self.bm25 = BM25Okapi([tokenize(f"{e.topic} {e.text}") for e in entries])

    def search(self, query: str, k: int = 3) -> list[tuple[KBEntry, float]]:
        """Return the top-k entries with their BM25 scores, best first."""
        scores = self.bm25.get_scores(tokenize(query, expand_hinglish=True))
        ranked = sorted(zip(self.entries, scores), key=lambda p: p[1], reverse=True)
        return [(e, round(float(s), 2)) for e, s in ranked[:k]]
