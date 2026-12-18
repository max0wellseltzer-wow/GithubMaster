"""proof.red: Checks that a test log shows a run with failures, then a run with none, and that the same tests failed then passed.

    python -S -B .claude/hooks/red.py LOG      prints RED OK, or the missing half; exit 0 only on OK
    python red.py --selftest

Log format (this piece's own, plain text): a run starts at a line beginning `RUN`; inside it, `FAILED <name>` and
`PASSED <name>` lines name the tests. Other lines are ignored. A run with a FAILED line is red; a run with none is green.
Checks: a red run comes before a green run that follows it, and the names that failed in the red run are exactly the
names that passed in that green run. Reads the one log; writes nothing.
Why: card 104 (bred from `card-build-receipt` x `claims.tests`, crossover): a receipt wants a red run and then a green
run; tests runs the tests; this child checks the order in one log, so "it passes" is not the same claim as "I saw it fail".
Cost every session: 0 at start; one run a card; it must take no more than 1 second. Stdlib only.
Measured: not measured (it changes no session).
"""

import sys
import tempfile
from pathlib import Path


def runs(text: str) -> list:
    """Each run as {"failed": set, "passed": set}, in log order. Lines before the first RUN are ignored."""
    found = []
    for line in text.splitlines():
        if line.startswith("RUN"):
            found.append({"failed": set(), "passed": set()})
        elif found and line.startswith("FAILED "):
            found[-1]["failed"].add(line[7:].strip())
        elif found and line.startswith("PASSED "):
            found[-1]["passed"].add(line[7:].strip())
    return found


def check(text: str) -> str:
    """'RED OK: ...' when a red run is followed by a green run with the same names; else the missing half."""
    log = runs(text)
    reds = [i for i, run in enumerate(log) if run["failed"]]
    if not log:
        return "RED MISSING: the log has no RUN lines"
    if not reds:
        return "RED MISSING: no run has a FAILED line"
    after = [i for i, run in enumerate(log) if i > reds[0] and not run["failed"]]
    if not after:
        return f"RED MISSING: no green run after red run {reds[0] + 1}"
    red, green = log[reds[0]], log[after[0]]
    if red["failed"] != green["passed"]:
        return (f"RED MISMATCH: run {reds[0] + 1} failed {sorted(red['failed'])}, "
                f"run {after[0] + 1} passed {sorted(green['passed'])}")
    return f"RED OK: run {reds[0] + 1} failed {len(red['failed'])}, run {after[0] + 1} passed the same names"


def selftest() -> int:
    bad = []
    red_then_green = "RUN\nFAILED t.test_a\nFAILED t.test_b\nRUN\nPASSED t.test_a\nPASSED t.test_b\n"
    bad += [f"red then green was refused: {check(red_then_green)}"] * (not check(red_then_green).startswith("RED OK"))
    bad += ["a green-only log passed"] * check("RUN\nPASSED t.test_a\nRUN\nPASSED t.test_a\n").startswith("RED OK")
    bad += ["green before red passed"] * check("RUN\nPASSED t.a\nRUN\nFAILED t.a\n").startswith("RED OK")
    bad += ["a log with different names passed"] * check("RUN\nFAILED t.a\nRUN\nPASSED t.b\n").startswith("RED OK")
    bad += ["a log with both runs red passed"] * check("RUN\nFAILED t.a\nRUN\nFAILED t.a\n").startswith("RED OK")
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "test.log"
        log.write_text(red_then_green, encoding="utf-8")
        bad += ["the log file was not refused on exit 0"] * (main(log) != 0)
    for item in bad:
        print("  " + item)
    print("proof.red FAILED" if bad else "proof.red OK")
    return 1 if bad else 0


def main(path: Path) -> int:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as err:
        print(f"REFUSED: {path} cannot be read: {err}")
        return 2
    verdict = check(text)
    print(verdict)
    return 0 if verdict.startswith("RED OK") else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: red.py LOG")
    sys.exit(main(Path(sys.argv[1])))
