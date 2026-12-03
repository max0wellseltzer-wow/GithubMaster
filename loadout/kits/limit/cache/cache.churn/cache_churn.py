"""cache.churn: which start source changes most often over the last N starts: a one-off told from a habit.

    python cache_churn.py [--last N]      top 5 sources by changes in the last N starts (default 20), read only
    python cache_churn.py --selftest

Card 144, bred from cache.lint (one pair of starts) x watch.churn (counting over time). Reads scratch/cache/blame.txt,
which cache.blame writes at each start (imported from it: cache.blame must be installed and have run). Edits nothing,
prints once when run: 0 tokens at start. Core only: counts whole-file changes per start, not lines. Measured: not measured.
Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.blame")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import cache_blame  # noqa: E402
import hookkit as kit  # noqa: E402


def table(top: Path, last: int = 20) -> list[tuple[int, str]]:
    """(changes, path) for every source seen, most changed first, ties by path."""
    runs, seen = cache_blame.history(top, last), set(cache_blame.sources(top))
    seen |= {rel for run in runs for rel in run}
    return sorted(((sum(rel in run for run in runs), rel) for rel in seen), key=lambda t: (-t[0], t[1]))


def main(argv: list[str]) -> int:
    last = int(argv[argv.index("--last") + 1]) if "--last" in argv[:-1] and argv[argv.index("--last") + 1].isdigit() else 20
    rows = table(Path.cwd(), last)
    if not cache_blame.history(Path.cwd()):
        print("no blame history: cache.blame has not run here")
        return 0
    for n, rel in rows[:5]:
        print(f"{n:3d} changes in the last {last} starts  {rel}")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    (top / "CLAUDE.md").write_text("x\n")
    (top / "a.md").write_text("x\n")
    (top / cache_blame.OUT).mkdir(parents=True)
    (top / cache_blame.OUT / "blame.txt").write_text(
        "## t1\n@@ CLAUDE.md +1 -0\n+x\n## t2\n## t3\n@@ CLAUDE.md +1 -1\n@@ rules/r.md +1 -0\n## t4\n@@ CLAUDE.md +1 -0\n")
    got = table(top, 20)
    bad = ["top wrong"] * (got[0] != (3, "CLAUDE.md"))
    bad += ["one-off missed"] * ((1, "rules/r.md") not in got)
    bad += ["window ignored"] * (table(top, 1)[0] != (1, "CLAUDE.md"))
    bad += ["empty history spoke"] * any(n for n, _ in table(kit.sandbox(), 5))
    return kit.report("cache.churn", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
