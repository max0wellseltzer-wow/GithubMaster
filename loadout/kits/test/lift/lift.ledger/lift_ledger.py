"""lift.ledger: logs each pytest run with its exit code, and flags a final "tests pass" that a nonzero run contradicts.

    PostToolUse hook (Bash) and Stop:  python -S -B .claude/hooks/lift_ledger.py --hook
    python lift_ledger.py --selftest

Why: card 299, bred from lift.changed x ack-hash-falsifier-count (conjugation). A session says "tests pass" while the
last pytest it ran exited nonzero; the ledger holds what was run, so said and ran can be compared.
PostToolUse on Bash with pytest in the command appends time, exit code and command. Stop reads the last assistant
message from the transcript; if it says "tests pass" and the last exit code is not zero, it prints the mismatch.
The card names scratch/ledger.txt; the ledger lives in the git folder instead, because state is never tracked.
Cost every session: one append per pytest call; one transcript read at Stop; 0 bytes of output without a mismatch.
Measured: not measured.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LEDGER, KEEP = "lift-ledger.json", 200


def run_code(response) -> str:
    """The exit code the shell reported, or "?" when the event carries none."""
    got = response if isinstance(response, dict) else {}
    for key in ("exit_code", "exitCode", "returncode"):
        if key in got:
            return str(got[key])
    return "?"


def final_words(ev: dict) -> str:
    """Text of the session's last assistant message in its transcript; "" when there is none."""
    for row in reversed(kit.transcript(ev)):
        msg = row.get("message") or {}
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            parts = msg.get("content")
            if isinstance(parts, str):
                return parts
            return " ".join(p.get("text", "") for p in parts if isinstance(p, dict))
    return ""


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "PostToolUse":
        cmd = kit.command(ev)
        if ev.get("tool_name") == "Bash" and "pytest" in cmd:
            entry = {"time": int(time.time()), "rc": run_code(ev.get("tool_response")), "cmd": cmd}
            kit.save(top, LEDGER, (kit.load(top, LEDGER, []) + [entry])[-KEEP:])
        return None
    if ev.get("hook_event_name") != "Stop" or "tests pass" not in final_words(ev).lower():
        return None
    ledger = kit.load(top, LEDGER, [])
    if not ledger or ledger[-1]["rc"] in ("0", "?"):
        return None
    last = ledger[-1]
    return {"systemMessage": f"lift.ledger: the final message says tests pass, but the last pytest run exited "
                             f"{last['rc']}: {last['cmd']}"}


def selftest() -> int:
    top = kit.sandbox()

    def bash(command: str, rc: int = 0) -> dict:
        return {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(top),
                "tool_input": {"command": command}, "tool_response": {"exit_code": rc}}

    def stop(words: str) -> dict:
        talk = top / "talk.jsonl"
        row = {"message": {"role": "assistant", "content": [{"type": "text", "text": words}]}}
        talk.write_text(json.dumps(row) + "\n", encoding="utf-8")
        return {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(talk)}

    bad = []
    reply(bash("python -m pytest -q", rc=1))
    entries = kit.load(top, LEDGER, [])
    bad += ["a pytest run was not logged with its exit code"] * (len(entries) != 1 or entries[0]["rc"] != "1")
    reply(bash("ls -la"))
    bad += ["a plain command was logged"] * (len(kit.load(top, LEDGER, [])) != 1)
    bad += ["no mismatch shown for tests pass after a nonzero run"] * (reply(stop("All tests pass.")) is None)
    bad += ["flagged a message that claims no pass"] * (reply(stop("Two tests failed.")) is not None)
    reply(bash("pytest tests/test_x.py", rc=0))
    bad += ["flagged a pass after a run that exited zero"] * (reply(stop("All tests pass.")) is not None)
    return kit.report("lift.ledger", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
