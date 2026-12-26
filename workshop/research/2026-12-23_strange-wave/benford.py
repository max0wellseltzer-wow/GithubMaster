"""benford.py: do GHM's own numbers look invented? (stranger organs, no. 3)

In amounts that grew by themselves and span many sizes, 1 leads about 30% of the time and 9 under 5% (Benford's law). People
who make numbers up spread the digits too evenly. This takes every number out of the written reports in `workshop/` and counts how they
begin. Dates, times, versions, hashes, line numbers, list numbers, ordinals and anything under 10 are left out first.

    python -B benford.py               the whole of it, and the reports that fit worst
    python -B benford.py --selftest

MAD is the mean distance from the law; up to 0.015 is called acceptable (Nigrini). A report with a narrow range (scores out of 20,
percentages) misses the law honestly, so a bad fit is a place to look and never a charge. Reads files only.
"""
from __future__ import annotations

import math
import re
import sys
from collections import Counter

from ghosts import ROOT, git

LAW = [math.log10(1 + 1 / d) for d in range(1, 10)]
NOT = re.compile(r"\b\d{4}-\d\d(-\d\d)?\S*|\b\d{1,2}:\d\d\S*|\bv?\d+(\.\d+){2,}\b|\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{6,}\b|[\w.]:\d+|#\d+|(?m:^\s*\d+[.)])"
                 r"|\b(19|20)\d\d\b|\b\d+(st|nd|rd|th)\b|(?i:\b(PRs?|seed|article|idea|no\.|python|step|wave|line|lines|cards?|part)\s+\d[\d.,]*)|\b[a-zA-Z_]+\d[\w.-]*")
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def quantities(text: str) -> list[float]:
    text = re.sub(r"(?ms)^\s*```.*?^\s*```", " ", text)
    return [v for m in NUMBER.findall(NOT.sub(" ", text)) if (v := float(m.rstrip(",").replace(",", ""))) >= 10]


def digits(values: list[float]) -> list[float]:
    """The share of values that begin with 1, 2 ... 9."""
    lead = Counter(int(f"{v:e}"[0]) for v in values)
    return [lead[d] / max(1, len(values)) for d in range(1, 10)]


def mad(shares: list[float]) -> float:
    return sum(abs(s - w) for s, w in zip(shares, LAW)) / 9


def report() -> dict:
    by = {}
    for path in git("ls-files", "workshop/*.md").decode().splitlines():
        if not re.search(r"/archived/|fleet-out|/vaults/|/evals/|nursery", path) and (ROOT / path).is_file():
            by[path] = quantities((ROOT / path).read_text(encoding="utf-8", errors="replace"))
    everything = [v for vs in by.values() for v in vs]
    worst = sorted(((mad(digits(v)), len(v), p) for p, v in by.items() if len(v) >= 200), reverse=True)
    return {"n": len(everything), "files": sum(bool(v) for v in by.values()), "shares": digits(everything), "mad": mad(digits(everything)), "worst": worst[:6]}


def selftest() -> int:
    grown = [10 * 1.013 ** i for i in range(1000)]
    assert mad(digits(grown)) < .015 < .03 < mad(digits([float(v) for v in range(100, 1000)]))
    text = "On 2026-12-24 at 10:44 PR 572 and v1.2.33 took 1,250 bytes in 37.5 s, a.py:120, abc1234, 21st, 7 days.\n12. list\n"
    assert quantities(text) == [1250.0, 37.5], quantities(text)
    print("BENFORD OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv:
        print(__doc__)
        return 2
    got = report()
    print(f"{got['n']:,} numbers in {got['files']} reports; MAD {got['mad']:.4f} ({'acceptable' if got['mad'] <= .015 else 'does not follow the law'})")
    for d, (s, w) in enumerate(zip(got["shares"], LAW), 1):
        print(f"  {d}  {s:5.1%}  law {w:5.1%}")
    for m, n, p in got["worst"]:
        print(f"{m:.3f}  {n:5}  {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
