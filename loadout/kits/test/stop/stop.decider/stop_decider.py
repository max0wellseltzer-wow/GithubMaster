"""PostToolUse hook: when the checks just passed, say once that the work may be done, so no turn is spent re-proving it.
Installed by stop.decider as .claude/hooks/stop_decider.py. Standard library only.

A session that has made its checks pass often goes on: it runs them again, re-reads what it changed, writes a recap.
Each of those turns re-reads the whole context (TOLL, ticket 25). This hook watches each shell command: when it is a
check (CHECK: tests, selftests, a gate, a lint) and its output shows a pass and no failure, it adds one line telling
the session that its checks pass and that, if every part of the task is done, it should stop now with one line. It
says so once, then stays quiet until a check FAILS: only a fail then a pass is news (2026-12-18: told once per passing
output, it said the same line 12 times in one session, ~1.4k tokens of rent; cache_hookbytes.py --breed). It never
refuses a call.

    --selftest
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".claude").is_dir()), HERE.parent)
CHECK = re.compile(r"(pytest|--selftests?\b|\btest(s)?\b|_test\.py|unittest|\bcheck|gate|ruff|flake8|mypy|npm (run )?test)", re.I)
FAILED = re.compile(r"(FAIL|Traceback|Error\b|error:|AssertionError|\bfailed\b|not ok)", re.I)
PASSED = re.compile(r"(\bok\b|passed|\bOK\b|GATE OK|0 faults|All .* pass)", re.I)
SAY = ("stop.decider: the checks you just ran pass. If every part of the task is done, stop now and say so in one line; "
       "do not run them again or re-read what you changed.")


def verdict(event: dict, seen: Path) -> str:
    ti = event.get("tool_input")
    command = str((ti if isinstance(ti, dict) else {}).get("command", ""))
    out = event.get("tool_response")
    text = json.dumps(out) if not isinstance(out, str) else out
    if not CHECK.search(command):
        return ""
    told = seen.read_text(encoding="utf-8").split() if seen.is_file() else []
    seen.parent.mkdir(parents=True, exist_ok=True)
    if FAILED.search(text):
        if told and told[-1] != "rearmed":
            seen.write_text("rearmed\n", encoding="utf-8")     # a check failed: the next pass is news again
        return ""
    if not PASSED.search(text) or (told and told[-1] != "rearmed"):
        return ""
    seen.write_text(hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:16] + "\n", encoding="utf-8")
    return SAY


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        seen = Path(tmp) / "told.txt"
        ev = lambda cmd, out: {"tool_input": {"command": cmd}, "tool_response": {"stdout": out}}  # noqa: E731
        bad += ["a passing check was not told"] * (verdict(ev("python -B x.py --selftests", "ok a\nok b\n"), seen) != SAY)
        bad += ["the same pass was told twice"] * (verdict(ev("python -B x.py --selftests", "ok a\nok b\n"), seen) != "")
        bad += ["a second, different pass was told again"] * (verdict(ev("pytest -q", "5 passed"), seen) != "")
        bad += ["a failing check was told to stop"] * (verdict(ev("pytest -q", "1 failed, 3 passed"), seen) != "")
        bad += ["a pass after a fail was not told"] * (verdict(ev("pytest -q", "4 passed"), seen) != SAY)
        bad += ["told twice after one fail"] * (verdict(ev("pytest -q", "4 passed in 2s"), seen) != "")
        bad += ["a non-dict tool_input was told"] * (verdict({"tool_input": [1]}, seen) != "")
        bad += ["a command that is no check was told"] * (verdict(ev("sed -n 1,5p a.py", "ok"), seen) != "")
    for line in bad:
        print("  " + line)
    print("DECIDER FAILED" if bad else "DECIDER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        sys.exit(0)
    event = event if isinstance(event, dict) else {}
    said = verdict(event, ROOT / ".claude" / "ledger" / f"decider-{re.sub(r'[^A-Za-z0-9_-]', '_', event.get('session_id') or 's')}.txt")
    if said:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": said}}))
