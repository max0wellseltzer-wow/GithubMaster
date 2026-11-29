"""Find the numbers a draft invents. A number in the draft (argv draft) that appears in none of the source texts
(--source, repeatable) and whose line carries no "(proposed)", "(confirmed)" or "(choice)" tag is UNTAGGED. Also flags MACHINE_CAP:
a goal capped by the local machine ("sized for this PC", "fits in 4 GB", "on this machine" next to a limit).
Skipped as non-claims: dates, years, shas, line citations inside backticks, item ids (GT37, M12, D22, E10), section
numbers (§9.4), list markers, and the numbers 0, 1 and 2.

    python proposed_numbers.py DRAFT.md --source MAX_TEXT.md [--source OTHER.md]
    python proposed_numbers.py --selftest
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NUM = re.compile(r"(?<![\w.§/-])[-+]?\d[\d,]*(?:\.\d+)?(?:e-?\d+)?%?(?![\w-])")
STRIP = [re.compile(p) for p in (
    r"`[^`]*`", r"\b\d{4}-\d{2}(?:-\d{2})?\b", r"\b[0-9a-f]{7,40}\b", r"§[\d.]+", r"\b[A-Z]{1,3}\d+\b",
    r"^\s*(?:\d+\.|[-*|>])\s", r"\b(?:19|20)\d{2}\b",
    r"^#+ [\d.]+",                                   # a heading's own section number
    r"\((?:1[0-9]|[1-9])\.\d+(?: point \w+| S\d)?(?=[ ,)])",   # "(15.1 point 4)", "(15.3 S6)": a section pointer
    r"\bpoint \d+\w?\b",                             # "point 1b" after a section pointer split by a line break
    r"\b(?:line|lines|L)\s?\d+(?:[-,]\s?\d+)*",      # "line 860", "lines 74-86"
    r"\b\d{4}\.\d{4,5}\b")]                          # an arXiv id (1207.7330)
TAG = re.compile(r"\((?:proposed|confirmed|choice|measured|from)\b", re.I)    # (from <source>), (measured <how>)
CAP = re.compile(r"sized for (?:this|the) (?:PC|machine)|fits? (?:in|on) \d+ ?GB|on this (?:PC|machine)[^.]*(?:<=|at most|"
                 r"under|limit)|limited to (?:this|the) (?:PC|machine)", re.I)
TRIVIAL = {"0", "1", "2"}


def norm(n: str) -> str:
    return n.replace(",", "").lstrip("+").rstrip("%")


def numbers(text: str) -> set[str]:
    return {norm(n) for n in NUM.findall(text)}


def scan(draft: str, sources: list[str]) -> list[tuple[int, str, str]]:
    known = set().union(*(numbers(s) for s in sources)) if sources else set()
    out: list[tuple[int, str, str]] = []
    for n, line in enumerate(draft.splitlines(), 1):
        if CAP.search(line):
            out.append((n, "MACHINE_CAP", CAP.search(line).group(0)))   # type: ignore[union-attr]
        if TAG.search(line):
            continue
        clean = line
        for p in STRIP:
            clean = p.sub(" ", clean)
        for raw in NUM.findall(clean):
            v = norm(raw)
            if v not in TRIVIAL and v not in known:
                out.append((n, "UNTAGGED", raw))
    return out


def _selftest() -> int:
    src = "Goal: interval coverage within 2 se; 30 fixtures."
    draft = ("coverage within 2 se over 2,000 worlds\n30 fixtures exact to 1e-12\n"
             "alarm within 200 bars (proposed)\nsee `panel.py:337` and GT37, §9.4, 2026-10-17, sha c81bef5\n"
             "goals sized for this PC\n### 12.3 Gap cards\nsee (15.1 point 4), line 860, arXiv 1207.7330, 2026-04\n"
             "1321 passed (from commit d989e87's message)\n")
    got = scan(draft, [src])
    kinds = [(n, k, v) for n, k, v in got]
    checks = [(1, "UNTAGGED", "2,000") in kinds, (2, "UNTAGGED", "1e-12") in kinds,
              not any(n == 3 for n, _, _ in kinds), not any(n == 4 for n, _, _ in kinds),
              any(n == 5 and k == "MACHINE_CAP" for n, k, _ in kinds),
              not any(v == "30" for _, _, v in kinds),
              not any(n in (6, 7, 8) for n, _, _ in kinds)]
    print(f"SELFTEST {'PASS' if all(checks) else 'FAIL'} {sum(checks)}/{len(checks)}" + ("" if all(checks) else f" {kinds}"))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(_selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--source", action="append", default=[])
    a = ap.parse_args()
    rows = scan(Path(a.draft).read_text(encoding="utf-8"), [Path(s).read_text(encoding="utf-8") for s in a.source])
    for n, k, v in rows[:200]:
        print(f"L{n:<5} {k:<12} {v}")
    caps = sum(1 for _, k, _ in rows if k == "MACHINE_CAP")
    print(f"untagged={len(rows) - caps} machine_cap={caps}")
    sys.exit(0 if not rows else 1)
