"""trim.retry: when the same command fails the same way again, sends back its last 5 lines and the turn of the first failure.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/trim_retry.py --hook
    python trim_retry.py --selftest

Card 236, bred from trim.shellonce x trim.same (crossover). trim.shellonce stops a repeated command and trim.same a
repeated output; this spots the same command failing with the same last 20 output lines. The first failure is
recorded in the git folder (trim-retry.json) with its turn; the second is answered with a 6-line note in place of the
output. A changed command or a changed output is never a retry. Silent when the Bash result carries no exit_code, or
it is 0.
Cost every session: one hook run per failed Bash call, nothing read at start.
Measured: not measured.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "trim-retry.json"
TAIL, KEEP = 20, 200


def fingerprint(command: str, lines: list) -> str:
    return hashlib.sha1("\n".join([command] + lines[-TAIL:]).encode("utf-8")).hexdigest()[:16]


def reply(ev: dict) -> dict | None:
    response = ev.get("tool_response")
    if not isinstance(response, dict) or response.get("exit_code") in (None, 0):
        return None
    text = f"{response.get('stdout') or ''}\n{response.get('stderr') or ''}"
    lines = [line for line in text.splitlines() if line.strip()]
    top, turn = kit.root(ev), len(kit.transcript(ev))
    seen = kit.load(top, STATE)
    key = fingerprint(kit.command(ev), lines)
    if key not in seen:
        seen[key] = {"turn": turn}
        kit.save(top, STATE, dict(list(seen.items())[-KEEP:]))
        return None
    note = [f"[trim.retry] same command, same failure as turn {seen[key]['turn']}. Last 5 lines:"] + lines[-5:]
    return kit.replace(response, "\n".join(note))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda command, out, code=1: {"cwd": str(top), "tool_input": {"command": command},
                                       "tool_response": {"stdout": out, "stderr": "", "exit_code": code}}
    out = "\n".join(f"log line {n}" for n in range(30)) + "\nAssertionError: boom"
    bad = ["the first failure was answered"] * (reply(ev("pytest -q", out)) is not None)
    second = reply(ev("pytest -q", out))
    note = second["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if second else ""
    bad += ["the second failure got no note"] * (second is None)
    bad += ["the note is not 6 lines"] * (len(note.splitlines()) != 6 or "AssertionError: boom" not in note)
    bad += ["a changed command was called a retry"] * (reply(ev("pytest -x", out)) is not None)
    bad += ["a success was answered"] * (reply(ev("pytest -q", out, 0)) is not None)
    return kit.report("TRIM RETRY", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
