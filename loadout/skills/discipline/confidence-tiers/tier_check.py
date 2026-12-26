"""tier_check.py - check that every claim in a draft carries a confidence tier, and that the tier's proof is there.

    python3 -B tier_check.py <draft.md | ->      # '-' reads stdin; exit 1 on any FAULT, WARN lines do not fail
    python3 -B tier_check.py --selftest

A claim is a bullet or numbered line. Its tier is one tag in the line:
  [S0] exact or proved       must give its proof:   "proof: <command or source>"
  [S1] estimated             must give its spread:  "n=", "±", "range" or "CI"
  [S2] speculative, testable must name its test:    "test: <how it could fail>"
  [S3] fascinating, unlikely must not be a premise: WARN when the line says so, therefore, means or implies
Lines with no tier tag are FAULT: UNTAGGED. Standard library only. Reads only.
"""
from __future__ import annotations

import re
import sys

CLAIM = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*)$")
TIER = re.compile(r"\[(S[0-3])\]")
NEEDS = {"S0": (re.compile(r"proof:\s*\S"), "S0 WITHOUT PROOF"),
         "S1": (re.compile(r"n=|±|\brange\b|\bCI\b"), "S1 WITHOUT SPREAD"),
         "S2": (re.compile(r"test:\s*\S"), "S2 WITHOUT TEST")}
SHAKY = re.compile(r"(?i)\b(therefore|means|implies|so we|so the)\b")


def check(lines: list[str]) -> tuple[list[str], dict]:
    faults, counts = [], {f"S{n}": 0 for n in range(4)}
    for number, line in enumerate(lines, 1):
        found = CLAIM.match(line)
        if not found:
            continue
        body = found.group(1)
        tags = TIER.findall(body)
        if not tags:
            faults.append(f"FAULT: UNTAGGED line {number}: {body[:60]}")
            continue
        tier = tags[0]
        counts[tier] += 1
        if tier in NEEDS and not NEEDS[tier][0].search(body):
            faults.append(f"FAULT: {NEEDS[tier][1]} line {number}: {body[:60]}")
        if tier == "S3" and SHAKY.search(body):
            faults.append(f"WARN: S3 used as a premise, line {number}: {body[:60]}")
    return faults, counts


def selftest() -> int:
    good = ["- Cache hit rate 0.8 [S0] proof: `cache.py stats` printed 0.8",
            "- Latency 12 ms [S1] n=40, range 10-15",
            "- Idea X helps [S2] test: rerun with X off and see if the count moves",
            "- Maybe a tide story [S3] fun only"]
    bad = ["- Plain claim with no tag", "- Bare proof [S0]", "- Bare spread [S1]", "- Bare test [S2]",
           "- Fun idea [S3] therefore we should ship it"]
    faults, counts = check(good)
    problems = [] if not faults else [f"good draft flagged: {faults}"]
    faults_bad, _ = check(bad)
    if len([f for f in faults_bad if f.startswith("FAULT")]) != 4 or len(faults_bad) != 5:
        problems.append(f"bad draft: expected 4 FAULT and 1 WARN, got {faults_bad}")
    problems += [] if counts == {"S0": 1, "S1": 1, "S2": 1, "S3": 1} else [f"counts wrong: {counts}"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv:
        print(__doc__)
        return 0
    text = sys.stdin.read() if argv[0] == "-" else open(argv[0], encoding="utf-8").read()
    faults, counts = check(text.splitlines())
    print("\n".join(faults) or "no faults")
    print("TIERS: " + "  ".join(f"{tier} {n}" for tier, n in counts.items()))
    return 1 if any(f.startswith("FAULT") for f in faults) else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
