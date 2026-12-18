"""route.fanout: Counts the live subagents and refuses a spawn once six are running.

    PreToolUse (Task) hook:   python -S -B .claude/hooks/route_fanout.py --hook    adds one to the count; over the cap, refuses
    SubagentStop hook:        python -S -B .claude/hooks/route_fanout.py --hook    takes one off, never below zero
    python -S -B .claude/hooks/route_fanout.py --selftest

Card 165, bred from route.pool x broadcast-spawn (pollination: the pool holds helpers, broadcast-spawn starts many with no
cap; this counts the live ones and stops a runaway). The count is kept in the git folder through hookkit's load/save. A
spawn over the cap is refused with one line of reason (hookkit's deny, not exit code 2); the count is not raised for it.
Silent for every other event and for a spawn under the cap. A batch of six or fewer is never refused.
Builds the core only: the count is per checkout, not per session, and a subagent that never stops (a crash) keeps its
slot until the file is cleared by hand. Cost every session: two small hook runs per spawn; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "route-fanout.json"
CAP = 6


def live(top) -> int:
    value = kit.load(top, NAME, {}).get("live", 0)
    return value if isinstance(value, int) and value > 0 else 0


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name")
    if name == "SubagentStop":
        top = kit.root(ev)
        kit.save(top, NAME, {"live": max(0, live(top) - 1)})
        return None
    if name != "PreToolUse" or ev.get("tool_name") != "Task":
        return None
    top = kit.root(ev)
    count = live(top)
    if count >= CAP:
        return kit.deny(f"route.fanout: {count} subagents are live, the cap is {CAP}. Wait for one to finish.")
    kit.save(top, NAME, {"live": count + 1})
    return None


def selftest() -> int:
    top = kit.sandbox()
    spawn = lambda: {"hook_event_name": "PreToolUse", "tool_name": "Task", "tool_input": {}, "cwd": str(top)}
    stop = lambda: {"hook_event_name": "SubagentStop", "cwd": str(top)}
    bad = []
    for _ in range(CAP):
        bad += ["a spawn under the cap was refused"] * (reply(spawn()) is not None)
    refused = reply(spawn())
    bad += ["a spawn over the cap was not refused"] * (refused is None or
                                                        refused["hookSpecificOutput"]["permissionDecision"] != "deny")
    bad += [f"count is {live(top)} after a refusal, not {CAP}"] * (live(top) != CAP)
    bad += ["a stop was answered"] * (reply(stop()) is not None)
    bad += ["a spawn after a stop was refused"] * (reply(spawn()) is not None)
    bad += [f"count is {live(top)} after a stop and a spawn, not {CAP}"] * (live(top) != CAP)
    bad += ["a Bash call changed the count"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                                        "tool_input": {}, "cwd": str(top)}) is not None
                                                 or live(top) != CAP)
    for _ in range(CAP + 2):
        reply(stop())
    bad += ["the count went below zero"] * (live(top) != 0)
    for _ in range(50):
        reply(spawn())
        reply(stop())
    bad += [f"count drifted to {live(top)} after 50 spawns and stops"] * (live(top) != 0)
    return kit.report("route.fanout", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
