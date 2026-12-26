"""PostToolUse and PostToolUseFailure hook: when the checks just passed, say once that the work may be done, so no turn is spent re-proving it.
Installed by stop.decider as .claude/hooks/stop_decider.py. Standard library only.

A session that has made its checks pass often goes on: it runs them again, re-reads what it changed, writes a recap.
Each of those turns re-reads the whole context (TOLL, ticket 25). This hook watches each shell command: when it is a
check (CHECK: it starts a test runner, a selftest or a lint; a command that only names one is none) and its output shows
a pass and no failure, and the session has edited a file (a first look at green tests is no end), it adds one line telling
the session that its checks pass and that, if every part of the task is done, it should stop now with one line. It
says so once, then stays quiet until a check FAILS (a failing command comes as PostToolUseFailure): only a fail then a
pass is news (2026-12-18: told once per passing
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
CHECK = re.compile(r"(?:^|&&|\|\||[;\n(])\s*(?:\w+=\S*\s+|(?:time|npx|uv run|poetry run|bundle exec|rtk)\s+)*"
                   r"(?:python[\d.]*(?:\s+-\w+)*\s+(?:-m\s+(?:pytest|unittest|mypy|ruff|flake8)\b|\S+\s+--selftests?\b)"
                   r"|(?:pytest|tox|jest|vitest|rspec|ctest|flake8|mypy|eslint|tsc|ruff check|cargo (?:test|clippy)|go (?:test|vet)|dotnet test"
                   r"|make (?:test|check)|(?:npm|pnpm|yarn)(?: run)? (?:test|lint)|(?:\./gradlew|gradle|mvn) test)(?![\w./-]))")
FAILED = re.compile(r"\b(?:FAIL(?:ED|URES?)?|ERRORS?|Traceback)\b|\b[1-9]\d* (?:failed|failing|failures?|errors?)\b|(?<!no )\b[Ee]rror:|\bnot ok\b"
                    r"|\bRan 0 tests\b|\bno tests\b")
PASSED = re.compile(r"\bok\b|\bpassed\b|\b0 faults\b|\bpassing\b|All .* pass|Success: no issues", re.I)
WORK = re.compile(r'"type":\s*"tool_use"[^{}]*"name":\s*"(?:Edit|Write|MultiEdit|NotebookEdit)"')
SAY = ("stop.decider: the checks you just ran pass. If every part of the task is done, stop now and say so in one line; "
       "do not run them again or re-read what you changed.")


def worked(event: dict) -> bool:
    """True when the session has used an editing tool, or there is no transcript to ask."""
    try:
        with open(str(event.get("transcript_path") or ""), encoding="utf-8", errors="replace") as rows:
            return any(WORK.search(row) for row in rows)
    except OSError:
        return True


def verdict(event: dict, seen: Path) -> str:
    ti = event.get("tool_input")
    command = str((ti if isinstance(ti, dict) else {}).get("command", ""))
    out = event.get("tool_response")
    text = "\n".join(str(out.get(k) or "") for k in ("stdout", "stderr")) if isinstance(out, dict) else str(out or "")
    if not CHECK.search(command):
        return ""
    told = seen.read_text(encoding="utf-8").split() if seen.is_file() else []
    if not seen.parent.is_dir():
        seen.parent.mkdir(parents=True)
        (seen.parent / ".gitignore").write_text("*\n", encoding="utf-8")       # flags, never work to commit
    if event.get("hook_event_name") == "PostToolUseFailure" or FAILED.search(text):
        if told and told[-1] != "rearmed":
            seen.write_text("rearmed\n", encoding="utf-8")     # a check failed: the next pass is news again
        return ""
    if not PASSED.search(text) or (told and told[-1] != "rearmed") or not worked(event):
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
        # 2026-12-24: unittest's plain OK was read as "nOK" and missed, `echo passed` was called a passing check, and a
        # failing command (it comes as PostToolUseFailure) never made the next pass news
        ran = lambda cmd, out="", err="": {"tool_input": {"command": cmd}, "tool_response": {"stdout": out, "stderr": err}}  # noqa: E731
        plain = "...........\n" + "-" * 70 + "\nRan 11 tests in 0.017s\n\nOK\n"
        new = lambda n: Path(tmp) / f"new{n}.txt"  # noqa: E731
        for n, (c, o, e) in enumerate((("python3 -m unittest discover -s tests", "", plain), ("cd app && python3 -m unittest -q", "", plain),
                                       ("pytest -q 2>&1 | tail -3", "11 passed in 0.2s", ""), ("cargo test", "test result: ok. 3 passed; 0 failed;", ""),
                                       ("ruff check .", "All checks passed!", ""), ("npm test", "Tests: 4 passed, 4 total", ""))):
            bad += [f"a real pass was not told: {c}"] * (verdict(ran(c, o, e), new(n)) != SAY)
        for n, (c, o) in enumerate((("grep check docs; echo passed", "passed"), ("ls tests", "ok.txt"), ("cat test_a.py", "assert ok"),
                                    ("git checkout main", "ok"), ("python3 -m unittest nothing", "Ran 0 tests in 0.000s\n\nOK"),
                                    ("grep -rn pytest docs", "docs/a.md: 5 passed"))):
            bad += [f"no passing check, but told: {c}"] * (verdict(ran(c, o), new(20 + n)) != "")
        seen = new(40)
        verdict(ran("pytest -q", "5 passed"), seen)
        verdict({"hook_event_name": "PostToolUseFailure", "tool_input": {"command": "pytest -q"}, "error": "Exit code 1\n1 failed"}, seen)
        bad += ["a pass after a failed command was not told"] * (verdict(ran("pytest -q", "5 passed"), seen) != SAY)
        log = Path(tmp) / "t.jsonl"
        log.write_text('{"message":{"content":[{"type":"tool_use","name":"Read","input":{}}]}}\n'
                       '{"tools":[{"name":"Edit","description":"the tool list, which newer transcripts hold too"}]}\n', encoding="utf-8")
        first = {**ran("pytest -q", "5 passed"), "transcript_path": str(log)}
        bad += ["told before any work was done"] * (verdict(first, new(41)) != "")
        log.write_text(log.read_text(encoding="utf-8").replace('"Read"', '"Edit"'), encoding="utf-8")
        bad += ["not told once work was done"] * (verdict(first, new(41)) != SAY)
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
