"""Pairs up notes that say the same thing: 5-word runs shared by two notes, Jaccard 0.6 or more.

    python -S -B dupe.py [repo]           each pair, its score and the line counts of both; nothing when none
    python -S -B dupe.py --selftest       proves it on a temp folder; exit 0 means it works

Card 209 (recall.dupe), bred from memory.recipes (the same instructions written again by hand) x recall.seen (what
was read already): shingles catch a near copy that a plain diff misses. Words are lower-case runs of letters and
digits; a note's shingles are its 5-word runs; two notes pair when shared shingles over all shingles is 0.6 or more.
Read only. Cost every session: 0 at start; it runs when someone runs it. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

SIZE, SAME = 5, 0.6
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def dupe_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts))


def dupe_words(text: str) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(words[i:i + SIZE]) for i in range(len(words) - SIZE + 1)}


def dupe_pairs(root: Path) -> list[tuple[float, str, str, int, int]]:
    """(score, note a, note b, lines in a, lines in b) for each pair at or above SAME, closest first."""
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in dupe_files(root)}
    sets = {p: dupe_words(t) for p, t in texts.items()}
    out = []
    names = list(texts)
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            both = sets[first] | sets[second]
            if not both:
                continue
            score = len(sets[first] & sets[second]) / len(both)
            if score >= SAME:
                out.append((round(score, 2), first.relative_to(root).as_posix(), second.relative_to(root).as_posix(),
                            len(texts[first].splitlines()), len(texts[second].splitlines())))
    return sorted(out, reverse=True)


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    body = ("always run the cache check before the first read of a session and write the result into the "
            "working notes so that the next session does not repeat the same search again")
    (root / "a.md").write_text(body + "\n", encoding="utf-8")
    (root / "copy.md").write_text(body + " and then tell the owner\n", encoding="utf-8")
    (root / "other.md").write_text("bread needs flour water salt yeast and an oven heated to two hundred\n",
                                   encoding="utf-8")
    pairs = dupe_pairs(root)
    bad = ["the planted near copy was not paired, or another pair was"] * (
        [(p[1], p[2]) for p in pairs] != [("a.md", "copy.md")])
    bad += ["the score for the planted copy is under 0.6"] * bool(not pairs or pairs[0][0] < SAME)
    bad += ["an empty folder paired something"] * bool(dupe_pairs(Path(tempfile.mkdtemp())))
    for item in bad:
        print("  " + item)
    print("recall.dupe FAILED" if bad else "recall.dupe OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    for score, first, second, lines_a, lines_b in dupe_pairs(root):
        print(f"{score}  {first} ({lines_a} lines)  {second} ({lines_b} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv))
