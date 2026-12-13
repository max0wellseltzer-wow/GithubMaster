"""The repo's own checks, tests and lint reach the session as one line when they pass; a failure reaches it whole.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_quiet.py
    python trim_quiet.py --selftest

A passing run has one thing to say, that it passed, and says it in pages: a selftest list, a test runner's dots, a
linter's file list. Claude Code calls PostToolUse only for a call that succeeded: a command that exits non-zero
reaches the model as an error ("Exit code 2", seen in this machine's transcripts) and this hook never sees it. So
what it shortens has exited 0. It acts only on one command, alone or after one `cd DIR &&` (the cwd Claude Code passes is already DIR), with no pipe, `;`,
`||`, `&&` past the cd, backtick or `#` (a pipe or a `|| true` exits 0 whatever the run did), that is a line of the
workspace's config/checks.txt (the gate's own list) or a test, lint or selftest run (RUNS). And even then an output
that names a failure (FAILS) passes whole. What the model gets instead: the command passed, how many lines and bytes
were not shown, and the output's last line (a runner's tally). The command is never changed; the same command with
` # all` on the end passes whole.
"""
from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path

RUNS = re.compile(r"^(python[\d.]*(\s+-\w+)*\s+(-m\s+(pytest|unittest|mypy|ruff|flake8)\b|\S+\s+--selftests?\b)|"
                  r"(pytest|ruff|flake8|mypy|eslint|tsc|cargo (test|clippy)|go (test|vet)|(npm|pnpm|yarn)( run)? (test|lint))\b)")
FAILS = re.compile(r"\b(FAIL(ED|URES?)?|ERRORS?|Traceback)\b|\b[1-9]\d* (failed|errors?)\b|(?<!no )\b[Ee]rror:")


def gate(cwd: str) -> set:
    try:
        lines = (Path(cwd or ".") / "config" / "checks.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    if out.get("interrupted") or out.get("isImage"):
        return None
    command = str((told.get("tool_input") or {}).get("command") or "").strip()
    lead = re.match(r"cd\s+(\"[^\"$`\\]*\"|'[^']*'|\S+)\s*&&\s*", command)   # a quoted path may hold spaces, never a $( or ` the shell would run (2026-12-04)
    run = re.sub(r"\s+2>&1$", "", command[lead.end():] if lead else command).strip()
    where = str(told.get("cwd") or (lead.group(1).strip("'\"") if lead else "."))    # Claude Code's cwd already has the cd
    if re.search(r"[|;&<>`#\n]", run.replace("2>&1", "")) or not (run in gate(where) or RUNS.match(run)):
        return None
    text = "\n".join(part for part in (out["stdout"], str(out.get("stderr") or "")) if part.strip())
    if FAILS.search(text) or text.count("\n") < 2:
        return None
    last = text.strip().splitlines()[-1].strip()[:200]
    line = (f"[trim.quiet: passed (exit 0); {len(text.splitlines())} lines, {len(text.encode())} bytes not shown. "
            f"Last line: {last}. The same command with ' # all' on the end shows them.]")
    if len(line.encode()) >= len(text.encode()):
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": line, "stderr": ""}}}


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    (tmp / "config").mkdir()
    (tmp / "config" / "checks.txt").write_text("# list\npython -S -B check.py --all\n", encoding="utf-8")
    passing = "ok  a\n" * 40 + "GATE OK (4 checks)\n"
    ask = lambda command, stdout=passing, **more: reply({"tool_name": "Bash", "cwd": str(tmp), "tool_input": {"command": command},  # noqa: E731
                                                       "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False, **more}})
    for command in ("python -S -B check.py --all", f"cd {shlex.quote(str(tmp))} && python -S -B check.py --all", f"cd {tmp.name} && python -S -B check.py --all", "python -m pytest -q", "pytest tests 2>&1",
                    "python -B x/install.py --selftest", "npm run lint", "cargo test"):
        told = ((ask(command) or {}).get("hookSpecificOutput") or {}).get("updatedToolOutput", {}).get("stdout", "")
        bad += [f"{command!r} passing was not one line"] * ("GATE OK (4 checks)" not in told or "\n" in told or "41 lines" not in told)
    for command in ("python -S -B check.py --all | tail -3", "pytest || true", "pytest; echo done", "pytest # all",
                    "python other.py", "ls -R", "pytest > log.txt"):
        bad += [f"{command!r} was shortened"] * (ask(command) is not None)
    for text in ("....F\n=== 1 failed, 4 passed ===\n", "x\nTraceback (most recent call last):\n  boom\n", "a\nb\nTRIM FAILED\n",
                 "a\nsrc/x.ts(3,1): error: TS2304\n"):
        for long in (text, passing + text):                          # long enough that only FAILS can keep it whole
            bad += [f"an output naming a failure was shortened: {long[-40:]!r}"] * (ask("pytest", stdout=long) is not None)
    bad += ["a one-line output was changed"] * (ask("pytest", stdout="5 passed\n") is not None)
    bad += ["an interrupted run was changed"] * (ask("pytest", interrupted=True) is not None)
    bad += ["another tool was changed"] * (reply({"tool_name": "Read", "tool_response": {"stdout": passing}}) is not None)
    bad += ["'0 errors' or 'no error:' counted as a failure"] * (ask("ruff check .", stdout="checked a.py\n" * 30 + "0 errors, no error: found\n") is None)
    bad += ["an output shorter than the line was changed"] * (ask("pytest", stdout="ok\nok\nok\n") is not None)
    for item in bad:
        print("  " + item)
    print("TRIM QUIET FAILED" if bad else f"TRIM QUIET OK ({len(passing.encode())} bytes -> "
          f"{len(ask('pytest')['hookSpecificOutput']['updatedToolOutput']['stdout'].encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
