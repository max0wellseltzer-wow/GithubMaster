"""cache.twins: a paragraph that appears twice in the start files, found by hash, so one copy can go.

    python cache_twins.py [FILE...]      prints `<bytes> bytes twice: file:line and file:line`; no FILE = the start sources
    python cache_twins.py --selftest

Card 150, bred from content-store (same bytes, same hash) x context-audit (what the start costs). Splits each file on
blank lines, ignores paragraphs under 40 characters, hashes the whitespace-normalised text, prints each repeat with both
places. Read only; 0 tokens at start; a saved copy is the cost saved. Core only: exact-text repeats, not near copies; the
card's wide-task floor (deleting a twin must not lower right answers) is not tested. Measured: not measured.
Standard library only.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.blame")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import cache_blame  # noqa: E402
import hookkit as kit  # noqa: E402


def twins(files: list[Path]) -> list[tuple[int, list[str]]]:
    """(bytes, ['file:line', ...]) for each paragraph seen more than once, biggest first."""
    seen: dict[str, tuple[int, list[str]]] = {}
    for f in files:
        try:
            lines = Path(f).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        block, start = [], 0
        for n, line in enumerate(lines + [""], 1):
            if line.strip():
                start, block = (n if not block else start), block + [line]
                continue
            text = " ".join(" ".join(block).split())
            if len(text) >= 40:
                size, where = seen.setdefault(hashlib.sha256(text.encode()).hexdigest(), (len(text.encode()), []))
                where.append(f"{f}:{start}")
            block = []
    return sorted(((size, where) for size, where in seen.values() if len(where) > 1), key=lambda t: -t[0])


def main(argv: list[str]) -> int:
    top = Path.cwd()
    for size, where in twins([Path(a) for a in argv] or [top / rel for rel in cache_blame.sources(top)]):
        print(f"{size} bytes twice: " + " and ".join(where))
    return 0


def selftest() -> int:
    top = kit.sandbox()
    para = "This paragraph is long enough to be counted as a twin of itself."
    (top / "a.md").write_text(f"# A\n\n{para}\n\nonly in a, and it is long enough to be counted, but unique here.\n")
    (top / "b.md").write_text(f"# B\n\n{para.replace(' ', '  ')}\n\nshort\n\nshort\n")
    got = twins([top / "a.md", top / "b.md"])
    bad = ["twin missed"] * (len(got) != 1 or len(got[0][1]) != 2)
    bad += ["wrong places"] * (not got or not got[0][1][0].endswith("a.md:3") or not got[0][1][1].endswith("b.md:3"))
    bad += ["short or unique flagged"] * (len(got) > 1)
    bad += ["false alarm"] * bool(twins([top / "a.md", top / "missing.md"]))
    return kit.report("cache.twins", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
