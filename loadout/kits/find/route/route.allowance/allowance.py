"""SubagentStart hook: a helper's allowance.
Installed by route.allowance as .claude/hooks/allowance.py. Standard library only.

It gives the subagent the allowance as context: how long its reply may be, in what shape, and after how many
tool calls it stops. A brief that asks for something else (a table of 40 rows) wins, and the line says so. Input that is not a JSON object of that event prints nothing. It writes nothing: until
2026-12-23 it also kept a line for each helper that ended, in a file with no reader (metabolismGHM), and
usageGHM counts helpers and their tokens from their transcripts. The numbers come from the workspace's settings
(env), else the defaults.
"""

from __future__ import annotations

import json
import os
import sys

LINES, CALLS = "GHM_HELPER_LINES", "GHM_HELPER_CALLS"
DEFAULT = {LINES: 12, CALLS: 25}


def number(name: str) -> int:
    value = os.environ.get(name, "")
    return int(value) if value.isascii() and value.isdigit() and int(value) else DEFAULT[name]


def allowance(lines: int, calls: int) -> str:
    return (f"Your allowance as a helper, where your brief does not ask for another length, shape or amount of work: reply in at most {lines} lines, under three headings: RESULT (what you "
            f"found or did), FILES (paths, with line numbers) and OPEN (what is not done or not known). Stop after "
            f"{calls} tool calls and reply with what you have; what was left goes under OPEN.")


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (ValueError, RecursionError):
        return 0
    kind = event.get("hook_event_name") if isinstance(event, dict) else None
    if kind == "SubagentStart":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": kind,
                                                 "additionalContext": allowance(number(LINES), number(CALLS))}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
