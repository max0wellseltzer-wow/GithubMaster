"""Lines of a doc with never/always/all/none that no test covers.

    python never.py DOC TESTDIR     prints each such line with no test (name or body) sharing two of its nouns
    python never.py --selftest

A noun here is any word of 4+ letters that is not a stop word, cut of a final s. A test is a file under TESTDIR. Reads only.
"""

import re
import sys
import tempfile
from pathlib import Path

ABSOLUTE = re.compile(r"\b(?:never|always|all|none|every)\b", re.I)
STOP = set("never always none every this that with from have been will must should does when then they them their there which what into only than also each about after before more most such these those".split())


def nouns(text: str) -> set:
    return {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP}


def uncovered(doc: str, tests: list) -> list:
    """tests: list of (name, body). A line is covered when one test shares >= 2 nouns with it."""
    bags = [nouns(n + " " + b) for n, b in tests]
    return [ln.strip() for ln in doc.splitlines() if ABSOLUTE.search(ln)
            and not any(len(nouns(ln) & bag) >= 2 for bag in bags)]


def selftest() -> int:
    tests = [("test_secrets_blocked", "def test(): assert deny(secrets_file)")]
    doc = "Secrets files are never read.\nWe always greet the moon politely.\nPlain line about secrets."
    got = uncovered(doc, tests)
    bad = [] if got == ["We always greet the moon politely."] else [f"wrong {got}"]
    bad += ["covered line flagged"] * bool(uncovered("Secrets files never read.", tests))
    bad += ["no tests means all flagged"] * (len(uncovered(doc, [])) != 2)
    for b in bad:
        print("  " + b)
    print("NEVER FAILED" if bad else "NEVER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 3:
        sys.exit("usage: never.py DOC TESTDIR")
    tests = [(p.name, p.read_text(encoding="utf-8", errors="replace")) for p in sorted(Path(sys.argv[2]).rglob("*")) if p.is_file()]
    print("\n".join(uncovered(Path(sys.argv[1]).read_text(encoding="utf-8"), tests)))
