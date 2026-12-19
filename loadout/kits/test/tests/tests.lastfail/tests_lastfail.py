"""Tells a starting session which tests failed on the last pytest run here.

    SessionStart hook (startup|clear|resume):  python -S -B .claude/hooks/tests_lastfail.py
    python tests_lastfail.py --order LOG      RED OK when a red run is followed by a green run covering the failed tests; exit 0 only then
    python tests_lastfail.py --selftest

Reads .pytest_cache/v/cache/lastfailed in the checkout: a JSON object whose keys are the ids of the tests that
failed. With entries, the session reads their count, the first SHOWN ids and the command that reruns them first.
Silent when the file is missing, unreadable or empty.
Carries the red-then-green order check (--order) from proof.red (folded 2026-12-18), reading real pytest output
(session header, short summary FAILED lines, -v lines, "N passed in Xs") as well as its own RUN/FAILED/PASSED log.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SHOWN = 6


HEAD = re.compile(r"^=+ test session starts")
SUMMARY = re.compile(r"^=*\s*(?:\d+ \w+(?:, )?)+.*\bin [\d.]+s")
FAIL_V = re.compile(r"^(\S+::\S+) (?:FAILED|ERROR)\b")
PASS_V = re.compile(r"^(\S+::\S+) PASSED\b")


def runs(text: str) -> list:
    """Runs in log order as {"failed": set, "passed": set, "red": bool, "green": bool}. A run starts at a `RUN` line,
    pytest's "test session starts" line, or the first result line after a run's summary line."""
    found, sealed = [], False
    new = lambda: found.append({"failed": set(), "passed": set(), "red": False, "green": False})
    for line in text.splitlines():
        if line.startswith("RUN") or HEAD.match(line):
            new()
            sealed = False
            continue
        is_sum = bool(SUMMARY.match(line))
        named = line.startswith(("FAILED ", "PASSED ", "ERROR ")) or FAIL_V.match(line) or PASS_V.match(line)
        if (named or is_sum) and (not found or sealed):
            new()
            sealed = False
        if not found:
            continue
        run, m = found[-1], None
        if line.startswith(("FAILED ", "ERROR ")):
            run["failed"].add(line.split(" ", 1)[1].split(" - ")[0].strip())
        elif line.startswith("PASSED "):
            run["passed"].add(line[7:].strip())
        elif m := FAIL_V.match(line):
            run["failed"].add(m[1])
        elif m := PASS_V.match(line):
            run["passed"].add(m[1])
        elif is_sum:
            run["red" if re.search(r"\b\d+ (?:failed|error)", line) else "green"] = True
            sealed = True
    return found


def order(text: str) -> str:
    """'RED OK: ...' when a red run is followed by a green run whose passes cover what failed; else the missing half.
    Reads real pytest output and the plain RUN/FAILED/PASSED log. A green run that lists no names (pytest -q) is taken on its summary."""
    log = runs(text)
    reds = [i for i, r in enumerate(log) if r["failed"] or r["red"]]
    if not log or not reds:
        return "RED MISSING: no run with a failure in the log"
    after = [i for i, r in enumerate(log) if i > reds[0] and not (r["failed"] or r["red"]) and (r["passed"] or r["green"])]
    if not after:
        return f"RED MISSING: no green run after red run {reds[0] + 1}"
    red, green = log[reds[0]], log[after[0]]
    if red["failed"] and green["passed"] and not red["failed"] <= green["passed"]:
        return (f"RED MISMATCH: run {reds[0] + 1} failed {sorted(red['failed'])}, "
                f"run {after[0] + 1} passed {sorted(green['passed'])}")
    return f"RED OK: run {reds[0] + 1} failed {len(red['failed'])}, run {after[0] + 1} passed"


def reply(ev: dict) -> dict | None:
    try:
        failed = list(json.loads((kit.root(ev) / ".pytest_cache" / "v" / "cache" / "lastfailed").read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return None
    if not failed:
        return None
    return kit.context("SessionStart", f"[tests.lastfail] {len(failed)} tests failed on the last run: "
                       + ", ".join(failed[:SHOWN]) + (" ..." if len(failed) > SHOWN else "") + ". Run them first: pytest --lf -q")


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad = ["spoke with no cache"] * (reply(ev) is not None)
    cache = top / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text("{}", encoding="utf-8")
    bad += ["spoke with no failures"] * (reply(ev) is not None)
    (cache / "lastfailed").write_text(json.dumps({f"tests/test_a.py::test_{n}": True for n in range(8)}), encoding="utf-8")
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["count missing"] * ("8 tests failed on the last run" not in text)
    bad += ["ids wrong"] * ("test_5" not in text or "test_6" in text)
    bad += ["rerun command missing"] * ("pytest --lf -q" not in text)
    (cache / "lastfailed").write_text("not json", encoding="utf-8")
    bad += ["spoke on a broken file"] * (reply(ev) is not None)
    red = ("=== test session starts ===\ncollected 2 items\n\ntests/test_a.py .F\n\n=== FAILURES ===\n___ test_b ___\n"
           "=== short test summary info ===\nFAILED tests/test_a.py::test_b - assert 1 == 2\n=== 1 failed, 1 passed in 0.12s ===\n")
    green = "=== test session starts ===\ncollected 2 items\n\ntests/test_a.py ..\n\n=== 2 passed in 0.10s ===\n"
    bad += [f"real pytest red then green refused: {order(red + green)}"] * (not order(red + green).startswith("RED OK"))
    bad += ["real pytest green then red passed"] * order(green + red).startswith("RED OK")
    bad += ["real pytest red only passed"] * order(red).startswith("RED OK")
    bad += ["pytest -v names not matched"] * (not order("t.py::test_a FAILED [50%]\n=== 1 failed in 0.1s ===\nt.py::test_a PASSED [100%]\n=== 1 passed in 0.1s ===\n").startswith("RED OK"))
    bad += ["pytest -v other names passed"] * order("t.py::test_a FAILED [50%]\n=== 1 failed in 0.1s ===\nt.py::test_z PASSED [100%]\n=== 1 passed in 0.1s ===\n").startswith("RED OK")
    own = "RUN\nFAILED t.test_a\nRUN\nPASSED t.test_a\n"
    bad += ["own RUN format refused"] * (not order(own).startswith("RED OK"))
    bad += ["own format with other names passed"] * order("RUN\nFAILED t.a\nRUN\nPASSED t.b\n").startswith("RED OK")
    return kit.report("TESTS LASTFAIL", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--order"] and len(sys.argv) == 3:
        try:
            verdict = order(Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace"))
        except OSError as err:
            sys.exit(f"REFUSED: {err}")
        print(verdict)
        sys.exit(0 if verdict.startswith("RED OK") else 1)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
