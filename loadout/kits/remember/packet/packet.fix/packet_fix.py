"""A resume starts from one fixed position, not a summary: the last commit, the next three moves, one command.

    UserPromptSubmit hook:  python -S -B .claude/hooks/packet_fix.py --hook   'next: a; b; c' and 'fix: <command>' are kept
    SessionStart hook:      python -S -B .claude/hooks/packet_fix.py --hook   startup|clear|resume: about ten lines, silent if none kept
    python packet_fix.py --selftest

State in the git folder (packet_fix.json), never tracked. The commit is read at resume, so it is always the real last one.
Core only: the moves and the command are what the session itself wrote with the two prompts; nothing is guessed from the
transcript, and "tests pass" is not tracked.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "packet_fix.json"


def reply(ev: dict) -> dict | None:
    top, state = kit.root(ev), None
    if ev.get("hook_event_name") == "UserPromptSubmit":
        want = kit.prompt(ev).strip()
        match = re.match(r"(next|fix):\s*(.+)", want, re.I | re.S)
        if not match:
            return None
        state = kit.load(top, NAME)
        if match.group(1).lower() == "next":
            state["moves"] = [m.strip() for m in match.group(2).split(";") if m.strip()][:3]
        else:
            state["command"] = " ".join(match.group(2).split())[:200]
        kit.save(top, NAME, state)
        return kit.context("UserPromptSubmit", f"[fix] kept: {len(state.get('moves', []))} moves, command {'set' if state.get('command') else 'not set'}")
    state = kit.load(top, NAME)
    if not state.get("moves") and not state.get("command"):
        return None
    last = kit.git(top, "log", "-1", "--format=%h %s").strip() or "no commit"
    lines = [f"[fix] fixed at: {last}", "next three moves:"]
    lines += [f"  {i}. {m}" for i, m in enumerate(state.get("moves", []), 1)]
    if state.get("command"):
        lines.append(f"one command that takes the fix: {state['command']}")
    return kit.context("SessionStart", "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke with nothing kept"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke on plain prompt"] * (reply(ev("UserPromptSubmit", prompt="hello next week")) is not None)
    reply(ev("UserPromptSubmit", prompt="next: write test; run it; commit; and a fourth"))
    reply(ev("UserPromptSubmit", prompt="fix: pytest -q tests/test_a.py"))
    said = (reply(ev("SessionStart")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["no commit"] * ("first" not in said)
    bad += ["moves"] * ("  3. commit" not in said or "fourth" in said.replace("commit; and a fourth", ""))
    bad += ["command"] * ("pytest -q tests/test_a.py" not in said)
    bad += ["too long"] * (len(said.splitlines()) > 10)
    return kit.report("PACKET FIX", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
