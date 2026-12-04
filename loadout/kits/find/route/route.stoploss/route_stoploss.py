"""route.stoploss: tells one subagent, once, that its tool results have passed its byte cap.

    PostToolUse hook:  python -S -B .claude/hooks/route_stoploss.py --hook
    python route_stoploss.py --selftest

Card 170, bred from route.allowance x subagent-loadout-trim (mediant): allowance caps a session; trim prices a worker;
this child cuts one worker off at its own cap. Inside a subagent (the event carries agent_id) it adds the size of each
tool result to route/spend.json in the git folder, per agent id. Past the cap (60,000 bytes; GHM_STOPLOSS_CAP overrides)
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

BOOK = "route/spend.json"


def cap() -> int:
    value = os.environ.get("GHM_STOPLOSS_CAP", "")
    return int(value) if value.isascii() and value.isdigit() and int(value) > 0 else 60000


def reply(ev: dict) -> dict | None:
    agent = str(ev.get("agent_id") or "")
    if ev.get("hook_event_name") != "PostToolUse" or not agent:
        return None
    top = kit.root(ev)
    book = kit.load(top, BOOK, {})
    spent = book.setdefault("bytes", {})
    said = book.setdefault("said", [])
    size = len(json.dumps(ev.get("tool_response"), ensure_ascii=False).encode("utf-8"))
    spent[agent] = int(spent.get(agent, 0)) + size
    line = None
    if spent[agent] > cap() and agent not in said:
        said.append(agent)
        line = (f"[stoploss] subagent {agent} has used {spent[agent]} bytes of tool results, over its cap of "
                f"{cap()}: stop and report what you have.")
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
    del os.environ["GHM_STOPLOSS_CAP"]
    return kit.report("route.stoploss", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
