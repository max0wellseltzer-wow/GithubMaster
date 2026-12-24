"""tiers.py - every claim in a draft must carry a confidence tier, and each tier must show what backs it.

    python3 -I tiers.py draft.md        (or '-' to read stdin; exit 1 on any FAULT, WARN does not fail)
    python3 -I tiers.py --selftest

A claim is a bullet or numbered line. Tags:
  [S0] exact or proved        needs "proof: <command, cell or source>"
  [S1] estimated              needs a spread: "n=", "+-", "±", "range" or "CI"
  [S2] guess you could test   needs "test: <what would show it wrong>"
  [S3] long shot              may not be used as a premise (WARN on therefore / means / implies / so we)
Ported from GithubMaster's confidence-tiers check for the claude.ai sandbox. Standard library only. Reads only.
"""
import re
import sys

BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?P<claim>.+)$")
TAG = re.compile(r"\[S([0-3])\]")
BACKING = [
    (re.compile(r"proof:\s*\S"), "no proof"),
    (re.compile(r"n=|\+-|±|\brange\b|\bCI\b"), "no spread"),
    (re.compile(r"test:\s*\S"), "no test"),
]
PREMISE = re.compile(r"(?i)\b(?:therefore|means|implies|so we|so the)\b")


def audit(text):
    """Returns (findings, tally) where tally counts claims per tier."""
    tally = [0, 0, 0, 0]
    findings = []
    for no, raw in enumerate(text.splitlines(), 1):
        m = BULLET.match(raw)
        if m is None:
            continue
        claim = m.group("claim")
        short = claim[:60]
        tier = TAG.search(claim)
        if tier is None:
            findings.append("FAULT line %d untagged: %s" % (no, short))
            continue
        level = int(tier.group(1))
        tally[level] += 1
        if level < 3:
            pattern, why = BACKING[level]
            if not pattern.search(claim):
                findings.append("FAULT line %d S%d with %s: %s" % (no, level, why, short))
        elif PREMISE.search(claim):
            findings.append("WARN line %d S3 used as a premise: %s" % (no, short))
    return findings, tally


def selftest():
    ok_draft = "\n".join([
        "- Total is 412 [S0] proof: summed column C",
        "- About 30 a day [S1] n=12, range 25-36",
        "- Weekend dip is staffing [S2] test: compare weeks with full rota",
        "- Moon phase matters [S3] just for fun",
    ])
    bad_draft = "\n".join([
        "1. No tag at all", "2. Sure thing [S0]", "3. Roughly [S1]", "4. Hunch [S2]",
        "5. Wild idea [S3] therefore we switch vendors",
    ])
    errors = []
    found, tally = audit(ok_draft)
    if found or tally != [1, 1, 1, 1]:
        errors.append("clean draft: %r %r" % (found, tally))
    found, _ = audit(bad_draft)
    if sum(f.startswith("FAULT") for f in found) != 4 or sum(f.startswith("WARN") for f in found) != 1:
        errors.append("bad draft: %r" % found)
    print("\n".join(errors) if errors else "selftest: ok")
    return 1 if errors else 0


def main(args):
    if args == ["--selftest"]:
        return selftest()
    if len(args) != 1:
        print(__doc__)
        return 2
    text = sys.stdin.read() if args[0] == "-" else open(args[0], encoding="utf-8").read()
    found, tally = audit(text)
    for line in found or ["no faults"]:
        print(line)
    print("TIERS " + " ".join("S%d=%d" % (i, n) for i, n in enumerate(tally)))
    return 1 if any(f.startswith("FAULT") for f in found) else 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as e:
        sys.exit(f"tiers: {e.strerror}: {e.filename}\nusage: python3 -I tiers.py draft.md|-")
