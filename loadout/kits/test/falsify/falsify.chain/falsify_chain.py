"""Prints the gap queue from one file: gaps with a test and a falsifier first, the rest after, none dropped.

    python -S -B .claude/hooks/falsify_chain.py gaps.md
    python falsify_chain.py --selftest

Why: a session that works from a raw list of gaps picks any of them, and a gap with no way to prove it wrong is
closed by opinion (card 283, reassorted from lift.decider and drill-gap-falsifier-queue: the decider picks one path;
this queues every gap, with its test and falsifier, so the order is stated). Each line of the file that starts with
"gap:" is split on "|" into fields "key: value". The queue is printed numbered, sorted by: a gap with a falsifier
before one without; then a gap with a test before one without; then file order. A gap with no falsifier line is
always printed, last, never dropped. Lines without "gap:" are ignored.
Silent: prints nothing when the file has no gap lines or does not exist.
Cost: 0 at start; run on demand; reads one file.
Measured: not measured.
Builds the core only: it orders and prints the queue; it does not decide which gap to close (that is the decider's job).
"""

from __future__ import annotations

import sys
from pathlib import Path


def parse_gap(line: str) -> dict | None:
    """{'gap': ..., 'test': ..., 'falsifier': ...} for a line that starts with 'gap:', else None."""
    if not line.strip().startswith("gap:"):
        return None
    fields = {}
    for part in line.split("|"):
        key, _, value = part.partition(":")
        if value.strip() or key.strip() in ("test", "falsifier"):
            fields[key.strip()] = value.strip()
    return {"gap": fields.get("gap", ""), "test": fields.get("test", ""), "falsifier": fields.get("falsifier", "")}


def queue(text: str) -> list:
    """The gaps in print order (stable sort: a falsifier first, then a test, then file order)."""
    gaps = [g for g in (parse_gap(line) for line in text.splitlines()) if g]
    return sorted(gaps, key=lambda g: (not g["falsifier"], not g["test"]))


def selftest() -> int:
    import tempfile
    bad = []
    text = "\n".join([
        "gap: login loses the session | test: test_login | falsifier: break the cookie and see it fail",
        "gap: export is slow | falsifier: time it on 10k rows",
        "gap: docs are stale",
        "gap: cache misses | test: test_cache",
        "a line that is not a gap",
    ])
    names = [g["gap"] for g in queue(text)]
    bad += [f"order was {names}"] * (names != ["login loses the session", "export is slow", "cache misses", "docs are stale"])
    bad += ["a gap with no falsifier was not last"] * (names[-1] != "docs are stale")
    path = Path(tempfile.mkdtemp()) / "gaps.md"
    path.write_text("no gaps here\n", encoding="utf-8")
    bad += ["silent case: a file with no gap lines produced a queue"] * (queue(path.read_text(encoding="utf-8")) != [])
    bad += ["a gap was dropped"] * (len(queue(text)) != 4)
    for item in bad:
        print("  " + item)
    print("FALSIFY.CHAIN FAILED" if bad else "FALSIFY.CHAIN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit("usage: falsify_chain.py gaps.md")
    source = Path(sys.argv[1])
    try:
        text = source.read_text(encoding="utf-8")
    except OSError:
        sys.exit(0)
    for number, gap in enumerate(queue(text), 1):
        tail = f" | test: {gap['test']}" if gap["test"] else ""
        print(f"{number}. {gap['gap']}{tail} | falsifier: {gap['falsifier'] or 'NONE'}")
