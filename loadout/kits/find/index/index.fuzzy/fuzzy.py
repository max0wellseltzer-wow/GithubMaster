"""index.fuzzy: the 3 known names nearest a misspelt word, by edit distance of 2 or less.

Card 186, bred from index.sugram x information-retrieval-scientist (crossover): edit-distance 1 matches catch the typos
that sugram's exact grams miss.

    python -B fuzzy.py <word>            prints up to 3 names, nearest first, as "name distance"; nothing when none is within 2
    python -B fuzzy.py --selftest

Reads names.txt in the git folder (one name per line, never tracked); prefix.py's --sort keeps it sorted. A name whose
length differs by more than 2 is skipped without measuring. Cost every session: 0 at start; one run per call.
Measured: not measured.
"""

import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

LIMIT, TOP = 2, 3


def edits(a: str, b: str, cap: int) -> int:
    """Levenshtein distance, or cap + 1 as soon as every cell of a row passes cap."""
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def nearest(names: list, word: str) -> list:
    close = []
    for name in names:
        if abs(len(name) - len(word)) > LIMIT:
            continue
        gap = edits(word, name, LIMIT)
        if gap <= LIMIT:
            close.append((gap, name))
    return [(name, gap) for gap, name in sorted(close)[:TOP]]


def selftest() -> int:
    bad = []
    names = ["index", "inde", "words", "sugram", "prefix", "fuzzy"]
    got = [name for name, _ in nearest(names, "indx")]
    bad += ["the misspelt word did not find index"] * ("index" not in got)
    bad += ["a name 3 edits away was returned"] * ("words" in got)
    bad += ["more than 3 names were returned"] * (len(got) > 3)
    bad += ["sugram was not the first answer for sugrm"] * (nearest(names, "sugrm")[:1] != [("sugram", 1)])
    bad += ["a far word printed names"] * (nearest(names, "zzzzzzzz") != [])
    bad += ["edit distance is wrong"] * (edits("kitten", "sitting", 9) != 3)
    return kit.report("INDEX FUZZY", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if len(a) != 1:
        sys.exit("usage: fuzzy.py <word> | --selftest")
    path = kit.home(kit.root({"cwd": os.getcwd()})) / "names.txt"
    try:
        names = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        names = []
    found = nearest(names, a[0])
    print("\n".join(f"{name} {gap}" for name, gap in found)) if found else None
