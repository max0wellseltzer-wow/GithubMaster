"""jargon - catch insider terms in a message to Max that arrive without a plain explanation (backs plain-terms).

A term passes if a gloss sits right next to it: in parentheses or after a dash/colon within ~80 characters
("landed on main (the shared copy on GitHub)"). Otherwise it's flagged with a suggested gloss. The glossary is
glossary.json beside this file - add a term the first time Max asks what something means.

    python jargon.py draft.md
    python jargon.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

GLOSSARY = Path(__file__).resolve().with_name("glossary.json")


def load_glossary(path: Path = GLOSSARY) -> dict:
    g = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(g, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in g.items()):
        raise ValueError("glossary must map term -> non-empty plain explanation")
    return g


ANALOGIES = Path(__file__).resolve().with_name("analogies.json")


def explain(term: str) -> str:
    """Plain gloss plus a natural analogy where one exists - the reverse metaphor: technical idea -> picture."""
    g = load_glossary()
    a = json.loads(ANALOGIES.read_text(encoding="utf-8"))
    key = next((k for k in list(g) + list(a) if k.lower() == term.lower()), None)
    if key is None:
        raise KeyError(f"no gloss or analogy for {term!r} - add one")
    parts = [g[key]] if key in g else []
    if key in a:
        parts.append(f"like {a[key]}")
    return f"{key}: " + "; ".join(parts)


def _pattern(term):
    if term == "D-number":
        return re.compile(r"\bD\d{2,3}\b")
    return re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", re.I)


def scan(text: str, glossary: dict | None = None) -> list:
    g = glossary if glossary is not None else load_glossary()
    flags = []
    for term, gloss in g.items():
        for m in _pattern(term).finditer(text):
            after = text[m.end():m.end() + 80]
            before = text[max(0, m.start() - 3):m.start()]
            explained = re.match(r"\s*[(—:-]|\s*,\s*(which|i\.e\.|meaning)", after) or before.rstrip().endswith("(")
            if not explained:
                flags.append({"term": m.group(0), "at": m.start(), "suggest": gloss})
    return flags


def _selftest() -> bool:
    ok = {}
    g = load_glossary()
    ok["the shipped glossary loads and covers Max's two real questions"] = "on main" in g and "H4" in g
    bad = "Landed on main and claimed the pen; D71 still applies to the H4 harness."
    terms = {f["term"].lower() for f in scan(bad, g)}
    ok["planted jargon message: every unexplained term is flagged"] = terms >= {"on main", "pen", "d71", "h4"}
    good = ("Landed on main (the shared copy on GitHub everyone pulls from) and claimed the pen - the one-writer "
            "lock sessions take turns holding.")
    ok["the same terms with a gloss next to them pass"] = scan(good, g) == []
    ok["a flag carries a ready-to-use gloss"] = all(f["suggest"] for f in scan(bad, g))
    ok["words that merely contain a term are not flagged (open, penalty)"] = scan("open the penalty file", g) == []
    ok["explain gives the gloss plus a natural analogy (reverse metaphor)"] = (
        explain("token bucket").startswith("token bucket: like a neuron's refractory period")
        and "GitHub" in explain("on main"))
    tmp = GLOSSARY.with_name("_bad_glossary_selftest.json")
    tmp.write_text('{"pen": ""}', encoding="utf-8")
    try:
        load_glossary(tmp)
        ok["planted bad glossary (empty explanation) is rejected"] = False
    except ValueError:
        ok["planted bad glossary (empty explanation) is rejected"] = True
    finally:
        tmp.unlink()
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    flags = scan(open(argv[0], encoding="utf-8").read())
    for f in flags:
        print(f"{f['term']!r} needs a gloss, e.g. ({f['suggest']})")
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
