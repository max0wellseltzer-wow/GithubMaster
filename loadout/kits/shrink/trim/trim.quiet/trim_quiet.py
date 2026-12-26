"""The repo's own checks, tests and lint reach the session as one line when they pass; a failure reaches it whole.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_quiet.py
    python trim_quiet.py --selftest
    python trim_quiet.py --noisefloor <transcript A> <transcript B> [--repo DIR]

A passing run has one thing to say, that it passed, and says it in pages: a selftest list, a test runner's dots, a
linter's file list. Claude Code calls PostToolUse only for a call that succeeded: a command that exits non-zero
reaches the model as an error ("Exit code 2", seen in this machine's transcripts) and this hook never sees it. So
what it shortens has exited 0. It acts only on one command, alone or after one `cd DIR &&` (the cwd Claude Code passes is already DIR), with no pipe, `;`,
`||`, `&&` past the cd, backtick or `#` (a pipe or a `|| true` exits 0 whatever the run did), that is a line of the
workspace's config/checks.txt (the gate's own list) or a test, lint or selftest run (RUNS). And even then an output
that names a failure (FAILS) passes whole. What the model gets instead: the command passed, how many lines and bytes
were not shown, and the runner's own tally (TALLY: `Ran 12 tests`, `OK (skipped=8)`, `3 passed, 1 skipped`), wherever
it stands: a test that prints would push it off the last line. Without one, the output's last line. Lines that name a
warning are counted, and the first is shown. The command is never changed; the same command with
` # all` on the end passes whole.
Carries the noise-floor verdict from trim.noisefloor (folded 2026-12-18): `python trim_quiet.py --noisefloor A.jsonl
B.jsonl [--repo DIR]` replays this trim over untrimmed run A and says "real" when the saving beats the gap between
A's and B's total tool-result bytes, "noise" otherwise. A command-line mode only; the hook costs the same.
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
TALLY = re.compile(r"^(Ran \d+ tests?\b.*|OK( \(.*\))?|=* ?\d+ (passed|skipped|xfailed|deselected)\b.*|test result: ok.*|"
                   r"\s*(Tests|Test Suites|Test Files):?\s+.*\d+ passed.*|# (tests|pass|skipped|todo) \d+)$")
WARNS = re.compile(r"\w*warn(ing)?s?\b", re.I)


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
    lead = re.match(r"cd\s+((?:\"[^\"$`\\]*\"|'[^']*'|\\')+|\S+)\s*&&\s*", command)   # a quoted path may hold spaces and ' (then it is quoted in parts), never a $( or ` the shell would run (2026-12-04)
    run = re.sub(r"\s+2>&1$", "", command[lead.end():] if lead else command).strip()
    where = str(told.get("cwd") or (lead.group(1).strip("'\"") if lead else "."))    # Claude Code's cwd already has the cd
    if re.search(r"[|;&<>`#\n]", run.replace("2>&1", "")) or not (run in gate(where) or RUNS.match(run)):
        return None
    text = "\n".join(part for part in (out["stdout"], str(out.get("stderr") or "")) if part.strip())
    if FAILS.search(text) or text.count("\n") < 2:
        return None
    lines = [row.strip() for row in text.strip().splitlines()]
    tally = [row for row in lines if TALLY.match(row)][-6:]
    warned = [row for row in lines if row not in tally and WARNS.search(re.sub(r"(?i)\b(0|no) warnings?\b", "", row))]
    said = f"Tally: {'; '.join(tally)[:300]}" if tally else f"Last line: {lines[-1][:200]}"
    if warned:
        said += f". {len(warned)} line{'s name' if len(warned) > 1 else ' names'} a warning, the first: {warned[0][:160]}"
    line = (f"[trim.quiet: passed (exit 0); {len(text.splitlines())} lines, {len(text.encode())} bytes not shown. "
            f"{said}. The same command with ' # all' on the end shows them.]")
    if len(line.encode()) >= len(text.encode()):
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": line, "stderr": ""}}}


def results(path: Path) -> list:
    """(command, stdout) for each tool result in a transcript; command is "" for a tool that is not Bash."""
    calls, out = {}, []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        content = (row.get("message") or {}).get("content") if isinstance(row, dict) else None
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                calls[part.get("id")] = (part.get("name"), (part.get("input") or {}).get("command", ""))
            if part.get("type") == "tool_result":
                text = part.get("content")
                if isinstance(text, list):
                    text = "".join(str(block.get("text", "")) for block in text if isinstance(block, dict))
                name, command = calls.get(part.get("tool_use_id"), ("", ""))
                out.append((command if name == "Bash" else "", str(text or "")))
    return out


def noisefloor(a: Path, b: Path, repo: str = ".") -> tuple:
    """(bytes this trim would cut from run A, gap in total tool-result bytes between runs A and B, "real" or "noise")."""
    rows_a, rows_b = results(a), results(b)
    cut = 0
    for command, text in rows_a:
        answer = reply({"tool_name": "Bash", "tool_input": {"command": command}, "tool_response": {"stdout": text, "stderr": ""},
                        "cwd": repo}) if command else None
        if answer:
            cut += len(text.encode()) - len(answer["hookSpecificOutput"]["updatedToolOutput"]["stdout"].encode())
    gap = abs(sum(len(t.encode()) for _, t in rows_a) - sum(len(t.encode()) for _, t in rows_b))
    return cut, gap, ("real" if cut > gap else "noise")


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    (tmp / "config").mkdir()
    (tmp / "config" / "checks.txt").write_text("# list\npython -S -B check.py --all\n", encoding="utf-8")
    passing = "ok  a\n" * 40 + "GATE OK (4 checks)\n"
    ask = lambda command, stdout=passing, **more: reply({"tool_name": "Bash", "cwd": str(tmp), "tool_input": {"command": command},  # noqa: E731
                                                       "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False, **more}})
    for command in ("python -S -B check.py --all", f"cd {shlex.quote(str(tmp))} && python -S -B check.py --all", f"cd {tmp.name} && python -S -B check.py --all",
                    "cd 'Max'\"'\"'s x' && python -S -B check.py --all", "cd 'Max'\\''s x' && python -S -B check.py --all", "python -m pytest -q", "pytest tests 2>&1",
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
    said = lambda text: ((ask("pytest", stdout=text) or {}).get("hookSpecificOutput") or {}).get("updatedToolOutput", {}).get("stdout", "")  # noqa: E731
    noisy = "....\n" * 40 + "x.py:3: DeprecationWarning: old() goes away\n" + "-" * 70 + "\nRan 12 tests in 0.1s\n\nOK (skipped=8)\nWARNING: 2 rows dropped\n"
    bad += ["the tally was lost behind what a test printed"] * ("Ran 12 tests in 0.1s" not in said(noisy) or "OK (skipped=8)" not in said(noisy))
    bad += ["warnings were not counted"] * ("2 lines name a warning" not in said(noisy) or "old() goes away" not in said(noisy))
    bad += ["a pytest tally was lost"] * ("3 passed, 1 skipped, 2 warnings in 0.1s" not in said("..s.\n" * 60 + "== 3 passed, 1 skipped, 2 warnings in 0.1s ==\nbye\n"))
    bad += ["'0 warnings' was counted as one"] * ("name" in said("checked a.py\n" * 30 + "Success: 0 warnings, no warnings\n"))
    def log(*bytes_):                                        # a transcript: one Bash call and its result per entry
        rows = []
        for i, text in enumerate(bytes_):
            rows.append(json.dumps({"message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": "pytest"}}]}}))
            rows.append(json.dumps({"message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": text}]}}))
        f = tmp / f"t{len(list(tmp.glob('t*.jsonl')))}.jsonl"
        f.write_text("\n".join(rows), encoding="utf-8")
        return f
    ta, tb, tc = log(passing, passing), log(passing, passing), log(passing, "x" * 20000)
    bad += ["noisefloor: a saving past the gap was not 'real'"] * (noisefloor(ta, tb, str(tmp))[2] != "real")
    bad += ["noisefloor: a saving under the gap was not 'noise'"] * (noisefloor(ta, tc, str(tmp))[2] != "noise")
    for item in bad:
        print("  " + item)
    print("TRIM QUIET FAILED" if bad else f"TRIM QUIET OK ({len(passing.encode())} bytes -> "
          f"{len(ask('pytest')['hookSpecificOutput']['updatedToolOutput']['stdout'].encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--noisefloor"] and len(sys.argv) >= 4:      # two untrimmed runs of one task: is the saving past their own gap?
        repo = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else "."
        cut, gap, said = noisefloor(Path(sys.argv[2]), Path(sys.argv[3]), repo)
        print(f"trim.quiet: saved {cut} bytes, run-to-run gap {gap} bytes: {said}")
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
