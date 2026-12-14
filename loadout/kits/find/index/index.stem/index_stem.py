"""index.stem: Adds the stemmed form of each word as an extra key, so an ending no longer hides a word from the index.

    python -S -B .claude/hooks/index_stem.py keys <words-file>   one "stem<TAB>word" line for each word whose stem differs
    python -S -B .claude/hooks/index_stem.py <word> ...          prints each word beside its stem
    python index_stem.py --selftest

A word loses at most one of ten suffixes (longest first), and only when what is left has three or more letters and
the word does not end in "ss": "indexes" -> "index", "queries" -> "query", "cats" -> "cat"; "class" and "is" are kept.
The word stays a key of its own: a stem is only added beside it, so no exact match is lost. Silent when no word has a
different stem.
Why: card 190 (index.words x information-retrieval-scientist, grafting): a query misses because of an ending. Parents:
index.words (the word table the keys go into) and the retrieval scientist's rule for endings.
Cost every session: disk only; the extra keys grow the postings (card bar: under 10%, not measured).
Quality floor (card 190): no exact match is lost on 50 queries (not measured). Kill test: recall rises by under 5
points on 40 queries with endings.
Measured: not measured.
Builds the core only: the stemmer and the key list. It does not write into an index.words build; the caller adds the lines.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SUFFIXES = [("ies", "y"), ("ied", "y"), ("ness", ""), ("ment", ""), ("ing", ""), ("ers", ""), ("ly", ""),
            ("ed", ""), ("es", ""), ("s", "")]


def stem_word(word: str) -> str:
    low = word.lower()
    for suffix, end in SUFFIXES:
        if low.endswith(suffix) and len(low) - len(suffix) >= 3 and not low.endswith("ss"):
            return low[: -len(suffix)] + end
    return low


def stem_keys(words: list) -> list:
    """(stem, word) for each word whose stem differs from the word, in the order given."""
    return [(stem_word(w), w) for w in words if stem_word(w) != w.lower()]


def stem_cli(argv: list) -> int:
    if argv[:1] == ["keys"]:
        words = [w.strip() for w in Path(argv[1]).read_text(encoding="utf-8").splitlines() if w.strip()]
        for stem, word in stem_keys(words):
            print(f"{stem}\t{word}")
        return 0
    for word in argv:
        print(f"{word} {stem_word(word)}")
    return 0


def selftest() -> int:
    bad = []
    if stem_word("indexes") != "index":
        bad.append("indexes did not stem to index")
    if stem_word("queries") != "query":
        bad.append("queries did not stem to query")
    if stem_word("class") != "class" or stem_word("is") != "is":
        bad.append("class or is was cut")
    if stem_word("index") != "index":
        bad.append("an exact word stemmed to something else")
    if stem_keys(["index", "cats", "is"]) != [("cat", "cats")]:
        bad.append(f"keys were {stem_keys(['index', 'cats', 'is'])}")
    if stem_keys(["index"]):
        bad.append("a word with no change gave a key")
    return kit.report("index.stem", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(stem_cli(sys.argv[1:]))
