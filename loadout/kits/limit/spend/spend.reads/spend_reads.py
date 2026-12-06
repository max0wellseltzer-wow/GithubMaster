"""spend.reads: Running total of bytes read; one warning at 40% of the window.

    PostToolUse hook (Read):  python -S -B .claude/hooks/spend_reads.py --hook
    python spend_reads.py --selftest

Adds the size of each file read (the file on disk, else the response's bytes) to a total kept per session in the git
folder. When the total passes 40% of the window (200000 tokens x 4 bytes = 800000 bytes; GHM_WINDOW_TOKENS
overrides) it prints one line, once per session; otherwise silent. Builds the core only: a file read in part counts
whole, and a read dropped by compaction still counts.
Why: card 127, bred from budget.window x budget.lean: a running total between the window's size and the lean rule.
Cost every session: 0 at start; one hook run per Read.
Measured: not measured. Dies if reads stay under 40% on 10 sessions, so it never fires.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "spend-reads.json"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse" or ev.get("tool_name") != "Read":
        return None
    top = kit.root(ev)
    ask = ev.get("tool_input") or {}
    try:
        size = (top / str(ask.get("file_path", ""))).stat().st_size
    except OSError:
        got = ev.get("tool_response")
        size = len((got if isinstance(got, str) else json.dumps(got)).encode("utf-8")) if got else 0
    state = kit.load(top, STATE)
    if state.get("sid") != ev.get("session_id"):
        state = {"sid": ev.get("session_id"), "bytes": 0, "said": False}
    state["bytes"] += size
    window = int(os.environ.get("GHM_WINDOW_TOKENS") or 200000) * 4
    speak = not state["said"] and state["bytes"] * 100 >= window * 40
    state["said"] = state["said"] or speak
    kit.save(top, STATE, state)
    if speak:
        return kit.context("PostToolUse", f"spend.reads: files read so far are {state['bytes']} bytes, "
                           f"{state['bytes'] * 100 // window}% of the window. Read less, or compact.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    os.environ["GHM_WINDOW_TOKENS"] = "1000"                  # window = 4000 bytes, 40% = 1600
    for name, n in (("a.txt", 1000), ("b.txt", 700), ("c.txt", 500)):
        (top / name).write_text("x" * n, encoding="utf-8")
    ev = lambda f, tool="Read": {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": "s", "tool_name": tool,
                                 "tool_input": {"file_path": str(top / f)}}
    bad = []
    bad += ["spoke at 25%"] * (reply(ev("a.txt")) is not None)
    first = reply(ev("b.txt"))
    bad += ["no warning at 42%"] * (not first or "1700 bytes" not in json.dumps(first))
    bad += ["warned twice"] * (reply(ev("c.txt")) is not None)
    bad += ["total not kept"] * (kit.load(top, STATE).get("bytes") != 2200)
    bad += ["counted a Grep"] * (reply(ev("a.txt", "Grep")) is not None or kit.load(top, STATE).get("bytes") != 2200)
    return kit.report("spend.reads", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
