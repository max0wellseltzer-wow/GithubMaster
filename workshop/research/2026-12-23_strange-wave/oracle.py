"""oracle.py: a deck of cards made of GHM's own hard-won lessons (Deck idea 201, after Brian Eno's Oblique Strategies).

A stuck session draws a card. Eno wrote his; these were paid for: each is a finding that a report in workshop/research put in bold,
with the report it comes from. Name your trouble and the nearest cards are dealt; name nothing and one is drawn.

    python -B oracle.py                  a card, any card
    python -B oracle.py WORDS...         the three nearest to your trouble
    python -B oracle.py all              the whole deck
    python -B oracle.py --selftest

A card was true of the run it came from. It is a nudge to think sideways, not a rule. Reads files only.
"""
from __future__ import annotations

import random
import re
import sys

from ghosts import ROOT, git, words

BOLD = re.compile(r"(?ms)^(?:[-*] |\d+\. )?\*\*([A-Z][^*]{20,150}[.?])\*\*")


def cards(text: str) -> list[str]:
    """The bold findings of a report: a whole sentence at the start of a paragraph that holds no path, code or aside."""
    return [s for m in BOLD.findall(text) if not re.search(r"[`/|(:]|\w\.\w|\bMax\b|^What was", s := " ".join(m.split())) and len(s.split()) > 4]


def deck() -> list[list[str]]:
    seen, out = set(), []
    for path in git("ls-files", "workshop/research/*.md").decode().splitlines():
        if "/nursery/" in path or not (ROOT / path).is_file():        # the nursery is words bred at random
            continue
        for card in cards((ROOT / path).read_text(encoding="utf-8", errors="replace")):
            if card not in seen:
                seen.add(card)
                out.append([card, re.sub(r"^workshop/research/|/README\.md$", "", path)])
    return out


def near(trouble: str, held: list[list[str]], n: int = 3) -> list[list[str]]:
    want = set(words(trouble))
    scored = sorted(((len(want & set(words(c[0]))), -i) for i, c in enumerate(held)), reverse=True)
    return [held[-i] for score, i in scored[:n] if score]


def selftest() -> int:
    text = "**A small test proves a small thing.** More.\n\nIn a **bold word** here. **Not at the start of a line at all.**\n\n- **Two judges who agree\nare one judge.** x\n**See `a.py` for the whole of it.**\n"
    assert cards(text) == ["A small test proves a small thing.", "Two judges who agree are one judge."], cards(text)
    held = [["Two judges who agree are one judge.", "a"], ["A small test proves a small thing.", "b"]]
    assert near("my test is small", held) == [held[1]] and near("zebra", held) == []
    print("ORACLE OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv and argv[0].startswith("-"):
        print(__doc__)
        return 2
    held = deck()
    dealt = held if argv == ["all"] else near(" ".join(argv), held) if argv else [random.choice(held)]
    for card, where in dealt or [["No card knows that trouble. That is worth something too.", "nowhere"]]:
        print(f"{card}\n    {where}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
