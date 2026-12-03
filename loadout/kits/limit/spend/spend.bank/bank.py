"""Which progress-log lines record a budget (a token figure) and which only record work.

    python .claude/hooks/bank.py <log>      prints 'budget lines: N' and 'work lines: M'
    python bank.py --selftest

A line records a budget when it holds a number tied to tokens: '12k tokens', '1,200 tok', 'tokens: 800', 'ctx 45%'
is not one. Blank lines are not counted. A plain grep for digits would also take dates, counts and line numbers; this
takes only a figure beside the word token(s)/tok. Builds the core only: two counts, no sum of the figures.
Why: card 125, bred from brain `token-bank-balance-check` x budget.bill: the bill's sum swapped for a line count, so
a log shows which entries record budget. Cost: 0 at start; one script run. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

FIGURE = re.compile(r"\d[\d,._]*\s*[kKmM]?\s*(?:tokens?|toks?)\b|\b(?:tokens?|toks?)\b\s*[:=~]?\s*\d", re.I)


def count(text: str) -> tuple[int, int]:
    lines = [x for x in text.splitlines() if x.strip()]
    spent = sum(1 for x in lines if FIGURE.search(x))
    return spent, len(lines) - spent


def selftest() -> int:
    log = ("2026-11-28 fixed the parser\n"
           "- ran tests, 12k tokens used\n"
           "\n"
           "- context now at tokens: 800\n"
           "- 3 files changed, 40 lines\n"
           "- spent 1,200 tok on the review\n"
           "- ctx 45% full\n"
           "- the tokenizer file moved\n")
    bad = []
    got = count(log)
    bad += [f"counts {got} != (3, 4)"] * (got != (3, 4))
    bad += ["empty log not (0, 0)"] * (count("") != (0, 0))
    digits = sum(1 for x in log.splitlines() if re.search(r"\d", x))
    bad += ["no better than a digit grep"] * (digits == got[0])
    for item in bad:
        print("  " + item)
    print("spend.bank FAILED" if bad else "spend.bank OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        spent, work = count(Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace"))
    except (IndexError, OSError) as err:
        sys.exit(f"usage: bank.py <log> ({err})")
    print(f"budget lines: {spent}\nwork lines: {work}")
