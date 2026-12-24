"""cache.order: the order start sources should load in, stable first, from how often each changed.

    python cache_order.py [--last N]      sources sorted by changes in the last N starts (default 30), stable first
    python cache_order.py --selftest

Card 143, bred from cache.tail (volatile text goes last) x trie-search (rank by data, not by guess). Counts come from
cache.churn.table over scratch/cache/blame.txt (cache.blame writes it). Prints advice only and edits nothing: 0 tokens
at start. Core only: a plain sort by (changes, path), no trie; the card's replay-of-20-starts proof is not built.
Measured: not measured. Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.blame"), str(HERE.parent / "cache.churn")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import cache_blame  # noqa: E402
import cache_churn  # noqa: E402
import hookkit as kit  # noqa: E402


def order(top: Path, last: int = 30) -> list[tuple[str, int]]:
    """(path, changes) with the least changed first; ties by path."""
    return [(rel, n) for n, rel in sorted(cache_churn.table(top, last), key=lambda t: (t[0], t[1]))]


def main(argv: list[str]) -> int:
    last = int(argv[argv.index("--last") + 1]) if "--last" in argv[:-1] and argv[argv.index("--last") + 1].isdigit() else 30
    if not cache_blame.history(Path.cwd()):
        print("no blame history: cache.blame has not run here")
        return 0
    for i, (rel, n) in enumerate(order(Path.cwd(), last), 1):
        print(f"{i}. {rel}  ({n} changes in the last {last} starts)")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    (top / "CLAUDE.md").write_text("x\n")
    (top / "CLAUDE.local.md").write_text("x\n")
    (top / cache_blame.OUT).mkdir(parents=True)
    log = top / cache_blame.OUT / "blame.txt"
    log.write_text("## t1\n@@ CLAUDE.local.md +1 -0\n## t2\n@@ CLAUDE.local.md +1 -0\n@@ CLAUDE.md +1 -0\n")
    before = log.read_text()
    got = order(top)
    bad = ["not stable first"] * (got != [("CLAUDE.md", 1), ("CLAUDE.local.md", 2)])
    bad += ["edited something"] * (log.read_text() != before)
    bad += ["empty history ranked changes"] * any(n for _, n in order(kit.sandbox()))
    # main(): the printed order, --last N (a bad or missing N keeps 30), and the no-history line (mutantsGHM
    # 2026-12-14: main was never run, 32 of 38 mutants lived).
    import contextlib
    import io
    import os
    whole = "1. CLAUDE.md  (1 changes in the last 30 starts)\n2. CLAUDE.local.md  (2 changes in the last 30 starts)\n"
    one = "1. CLAUDE.local.md  (1 changes in the last 1 starts)\n2. CLAUDE.md  (1 changes in the last 1 starts)\n"
    here = os.getcwd()
    try:
        for where, argv, want in ((top, [], whole), (top, ["--last", "1"], one), (top, ["--last"], whole),
                                  (top, ["--last", "x"], whole), (kit.sandbox(), [], "no blame history: cache.blame has not run here\n")):
            os.chdir(where)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = main(argv)
            bad += [f"main {argv} printed {out.getvalue()!r}"] * (out.getvalue() != want)
            bad += [f"main {argv} exit {code}"] * (code != 0)
    finally:
        os.chdir(here)
    return kit.report("cache.order", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
