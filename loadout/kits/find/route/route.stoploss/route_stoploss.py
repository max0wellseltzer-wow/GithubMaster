"""route.stoploss: tells one subagent, once, that its tool results have passed its byte cap.

    PostToolUse hook:  python -S -B .claude/hooks/route_stoploss.py --hook
    python route_stoploss.py --selftest

Card 170, bred from route.allowance x subagent-loadout-trim (mediant): allowance caps a session; trim prices a worker;
this child cuts one worker off at its own cap. Inside a subagent (the event carries agent_id) it adds the size of what the
helper READ from each tool to route/spend.json in the git folder, per agent id: a Read's text, a command's output, a
search's answer. An Edit or a Write counts nothing (its event carries the whole file; the helper reads one line), and a
picture nothing (it is paid by its size on screen, not by its bytes). Past the cap (200,000 bytes, about 50,000 tokens;
until 2026-12-24 60,000, which three middling files pass; GHM_STOPLOSS_CAP overrides)
it says one stop line for that agent and is silent for it after that. Silent for the session's own calls (no agent_id),
under the cap, and after it has spoken. Stdlib only; never calls a model or the network. Cost every session: one hook run
per tool call inside a subagent; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BOOK, CAP = "route/spend.json", 200_000
WRITERS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def cap() -> int:
    value = os.environ.get("GHM_STOPLOSS_CAP", "")
    return int(value) if value.isascii() and value.isdigit() and int(value) > 0 else CAP


def read_bytes(ev: dict) -> int:
    """How many bytes of this tool's answer the helper read."""
    got = ev.get("tool_response")
    if ev.get("tool_name") in WRITERS:
        return 0
    if isinstance(got, dict):
        file = got.get("file")
        if isinstance(file, dict):                               # Read: the text it was shown; a picture has base64 instead
            got = file.get("content") or ""
        elif "stdout" in got or "stderr" in got:
            got = f"{got.get('stdout') or ''}{got.get('stderr') or ''}"
    return len((got if isinstance(got, str) else json.dumps(got, ensure_ascii=False)).encode("utf-8", "replace"))


def reply(ev: dict) -> dict | None:
    agent = str(ev.get("agent_id") or "")
    if ev.get("hook_event_name") != "PostToolUse" or not agent:
        return None
    top = kit.root(ev)
    book = kit.load(top, BOOK, {})
    spent = book.setdefault("bytes", {})
    said = book.setdefault("said", [])
    size = read_bytes(ev)
    if not size:
        return None
    spent[agent] = int(spent.get(agent, 0)) + size
    line = None
    if spent[agent] > cap() and agent not in said:
        said.append(agent)
        line = (f"[stoploss] subagent {agent} has read {spent[agent]:,} bytes of tool results, over its cap of "
                f"{cap():,}: stop and report what you have.")
    kit.save(top, BOOK, book)
    return kit.context("PostToolUse", line) if line else None


def selftest() -> int:
    top = kit.sandbox()
    os.environ["GHM_STOPLOSS_CAP"] = "100"
    call = lambda agent, text: {"hook_event_name": "PostToolUse", "cwd": str(top), "agent_id": agent,
                                "tool_response": {"stdout": text}}
    bad = []
    bad += ["a small result from a subagent spoke"] * (reply(call("a1", "ok")) is not None)
    first = reply(call("a1", "x" * 300))
    bad += ["an over-cap subagent was not stopped"] * (first is None or "a1" not in first["hookSpecificOutput"]["additionalContext"])
    bad += ["the same subagent was told twice"] * (reply(call("a1", "x" * 300)) is not None)
    bad += ["a session's own call was judged"] * (reply({"hook_event_name": "PostToolUse", "cwd": str(top),
                                                       "tool_response": {"stdout": "x" * 300}}) is not None)
    bad += ["another subagent under its cap was stopped"] * (reply(call("a2", "ok")) is not None)
    whole = {"filePath": "a.py", "oldString": "1", "newString": "2", "originalFile": "x" * 900}
    bad += ["a small edit of a big file was counted as reading it"] * (reply({**call("a3", ""), "tool_name": "Edit", "tool_response": whole}) is not None)
    bad += ["a file's text was not counted"] * (reply({**call("a4", ""), "tool_name": "Read", "tool_response": {"type": "text", "file": {"content": "x" * 300}}}) is None)
    bad += ["a picture's bytes were counted as text"] * (reply({**call("a5", ""), "tool_name": "Read", "tool_response": {"type": "image", "file": {"base64": "x" * 900}}}) is not None)
    del os.environ["GHM_STOPLOSS_CAP"]
    bad += ["three middling files pass the shipped cap"] * (cap() < 150_000)
    return kit.report("route.stoploss", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
