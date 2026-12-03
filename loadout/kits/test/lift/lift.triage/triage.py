"""triage.py <file>: every numeric claim in a file, listed by code, with the five-bin sheet for a second reader.

    python triage.py <file>           one row per number: line, column, number, the line's words
    python triage.py --selftest

Builds the core only: the extractor and the sheet. It starts no reader; the second reader is a session the owner
starts under the harness audit/corpus-triage-spark.md, handed this list. The extractor takes every digit run
(1,234  3.5  1e-6  50%  v2 ones included): none is skipped, and --selftest checks that every digit of a text lies
inside a listed number. The bins: checked (a test or a tool shows it), known (a cited source), failed (shown
wrong), uncheckable (nothing here can decide it), open (not sorted yet; the card names four, this fifth keeps the
unsorted visible). Exit 0; the last line says how many numbers on how many lines.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?|\.\d+")
BINS = ("checked", "known", "failed", "uncheckable", "open")


def claims(text: str) -> list[tuple[int, int, str, str]]:
    """(line, column, number, the line's text) for every number in the text, in order."""
    return [(n, m.start() + 1, m.group().rstrip(","), row.strip()[:100])
            for n, row in enumerate(text.splitlines(), 1) for m in NUM.finditer(row)]


def sheet(name: str, text: str) -> str:
    rows = claims(text)
    out = [f"# {name}: {len(rows)} numbers", "# Sort each into one bin: " + " | ".join(BINS)]
    out += [f"[open] {n}:{c}  {num}  | {words}" for n, c, num, words in rows]
    out.append(f"{len(rows)} numbers on {len({r[0] for r in rows})} lines")
    return "\n".join(out)


def selftest() -> int:
    text = "It took 1,234 ms (3.5%), 1e-6 s, v2 at 0.5; 12:30 on 2026-11-30.\n\nNothing here.\nx = 40\n"
    rows = claims(text)
    covered = set()
    spans = [(n, c - 1, c - 1 + len(num)) for n, c, num, _ in rows]
    for n, row in enumerate(text.splitlines(), 1):
        for i, ch in enumerate(row):
            if ch.isdigit() and not any(n == a and b <= i < e for a, b, e in spans):
                covered.add((n, i))
    bad = [f"digits not in a listed number: {sorted(covered)}"] * bool(covered)
    nums = [r[2] for r in rows]
    bad += [f"missed a number: {nums}"] * (not {"1,234", "3.5", "1e-6", "0.5", "40", "2026", "30"} <= set(nums))
    bad += ["listed a number on an empty line"] * any(r[0] in (2, 3) for r in rows)
    out = sheet("t", text)
    bad += ["sheet lacks its bins or its count line"] * ("uncheckable" not in out or f"{len(rows)} numbers on 2 lines" not in out)
    bad += ["a text with no number was not empty"] * bool(claims("no digits at all"))
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("triage FAILED" if bad else "triage OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit("usage: python triage.py <file>")
    print(sheet(sys.argv[1], Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")))
