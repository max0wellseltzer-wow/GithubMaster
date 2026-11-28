"""SubagentStart and SubagentStop hook: a helper's allowance, and one line for every helper that ended.
Installed by route.allowance as .claude/hooks/allowance.py. Standard library only.

At SubagentStart it gives the subagent the allowance as context: how long its reply may be, in what shape,
and after how many tool calls it stops. At SubagentStop it appends one line to .claude/state/helpers.txt:
the time, the subagent's type and id, and the token counts the hook input carries. What the input does not
carry is written UNKNOWN, never worked out. Input that is not a JSON object of one of those two events
prints nothing and writes nothing. The numbers come from the workspace's settings (env), else the defaults.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

LOG = ".claude/state/helpers.txt"
LINES, CALLS = "GHM_HELPER_LINES", "GHM_HELPER_CALLS"
DEFAULT = {LINES: 12, CALLS: 25}


def number(name: str) -> int:
    value = os.environ.get(name, "")
    return int(value) if value.isascii() and value.isdigit() and int(value) else DEFAULT[name]


def allowance(lines: int, calls: int) -> str:
    return (f"Your allowance as a helper: reply in at most {lines} lines, under three headings: RESULT (what you "
            f"found or did), FILES (paths, with line numbers) and OPEN (what is not done or not known). Stop after "
            f"{calls} tool calls and reply with what you have; what was left goes under OPEN.")


def word(value) -> str:
    return "".join(str(value or "").split())[:60] or "UNKNOWN"


def ended(event: dict) -> str:
    usage = event.get("usage")
    pool = dict(event, **(usage if isinstance(usage, dict) else {}))
    counts = [f"{word(key)}={pool[key]}" for key in sorted(pool) if key.endswith("tokens") and type(pool[key]) is int]
    return " ".join([time.strftime("%Y-%m-%dT%H:%M:%S"), "type=" + word(event.get("agent_type")),
                     "id=" + word(event.get("agent_id")), *(counts or ["tokens=UNKNOWN"])])


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (ValueError, RecursionError):
        return 0
    kind = event.get("hook_event_name") if isinstance(event, dict) else None
    if kind == "SubagentStart":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": kind,
                                                 "additionalContext": allowance(number(LINES), number(CALLS))}}))
    elif kind == "SubagentStop":
        try:
            # The event's cwd names the git worktree a session works in; the hook's own place would be the main checkout.
            log_file = Path(str(event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".")) / LOG
            log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(log_file, "a", encoding="utf-8") as log:
                log.write(ended(event) + "\n")
        except OSError:
            pass                                      # a line that cannot be written never stops a helper
    return 0


if __name__ == "__main__":
    sys.exit(main())
