"""spend.abort: Denies a tool call past its per-tool-name limit in abort.json.

    PreToolUse hook (every tool):  python -S -B .claude/hooks/spend_abort.py --hook
    python spend_abort.py --selftest

.claude/abort.json maps a tool name to its call limit for one session, e.g. {"Bash": 300, "WebFetch": 60}; the
installer writes defaults when the file is absent. Calls are counted per tool name in the git folder, reset when the
session id changes. The call past the limit is denied with the count and the file to edit; a tool with no entry,
or no abort.json, is never touched (silent). Builds the core only: limits are call counts, not units or bytes.
Why: card 129, bred from budget.stop x the found Bright Data governor skill: abort thresholds per tool kind, so
one noisy tool cannot use the whole budget.
Cost every session: 0 at start; one hook run per tool call.
Measured: not measured. Dies if a task is blocked that finished within budget without it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CONF = Path(".claude") / "abort.json"
STATE = "spend-abort.json"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse":
        return None
    top, tool = kit.root(ev), str(ev.get("tool_name") or "")
    try:
        limit = json.loads((top / CONF).read_text(encoding="utf-8")).get(tool)
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(limit, int) or isinstance(limit, bool):
        return None
    state = kit.load(top, STATE)
    if state.get("sid") != ev.get("session_id"):
        state = {"sid": ev.get("session_id"), "n": {}}
    n = state["n"].get(tool, 0)
    if n >= limit:
        return kit.deny(f"spend.abort: {tool} was called {n} times, its limit is {limit}. "
                        f"Raise it in .claude/abort.json if this is meant.")
    state["n"][tool] = n + 1
    kit.save(top, STATE, state)
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, sid="s": {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid, "tool_name": tool}
    bad = []
    bad += ["spoke with no abort.json"] * (reply(ev("Bash")) is not None)
    (top / CONF).parent.mkdir(parents=True)
    (top / CONF).write_text(json.dumps({"Bash": 2}), encoding="utf-8")
    bad += ["refused under the limit"] * (reply(ev("Bash")) is not None or reply(ev("Bash")) is not None)
    third = reply(ev("Bash"))
    bad += ["third call allowed"] * (not third or "deny" not in json.dumps(third))
    bad += ["a tool with no entry was touched"] * (reply(ev("Read")) is not None)
    bad += ["limit survived a new session"] * (reply(ev("Bash", "s2")) is not None)
    return kit.report("spend.abort", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
