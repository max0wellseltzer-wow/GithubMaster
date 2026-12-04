"""route.survival: Counts the helpers that returned a kept result, and the bytes each kept result cost.

    SubagentStop hook:  python -S -B .claude/hooks/route_survival.py --hook     appends one row; says nothing
    python -S -B .claude/hooks/route_survival.py --report                       the rate kept, and bytes per kept result
    python -S -B .claude/hooks/route_survival.py --selftest

Card 166, bred from broadcast-spawn x route.helpcost (heterosis: helpcost prices one helper, broadcast-spawn reports the
survival; this prints survived over spawned and the cost per survivor). Each stop appends a row: an id, the bytes the helper
returned, and kept yes or no, read from a line "kept: yes" or "kept: no" in the helper's last message (no line: no). Rows
are kept in the git folder through hookkit's load/save, the last 500. Bytes per kept result is all bytes returned, divided
by the kept count. Silent on every hook call and when no row exists: --report then says so.
Builds the core only: the helper's last message is read from the event's "last_assistant_message" field when Claude Code
gives it; when it does not, every row reads as no bytes and not kept. Cost every session: one hook run per subagent stop;
0 at start. Read only otherwise. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "route-survival.json"
KEEP = 500
KEPT = re.compile(r"^kept:\s*(yes|no)\s*$", re.M | re.I)


def kept(text: str) -> bool:
    found = KEPT.findall(text)
    return bool(found) and found[-1].lower() == "yes"


def row(ev: dict, count: int) -> dict:
    text = str(ev.get("last_assistant_message") or "")
    return {"id": str(ev.get("agent_id") or count), "bytes": len(text.encode("utf-8")), "kept": kept(text)}


def summary(rows: list) -> str:
    if not rows:
        return "no helper stops recorded"
    keep = [r for r in rows if r["kept"]]
    rate = len(keep) / len(rows)
    per = sum(r["bytes"] for r in rows) / len(keep) if keep else 0
    return (f"{len(keep)} of {len(rows)} helpers kept a result ({rate:.0%}); "
            + (f"{per:.0f} bytes per kept result" if keep else "no kept result"))


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SubagentStop":
        return None
    top = kit.root(ev)
    rows = kit.load(top, NAME, [])
    rows = rows if isinstance(rows, list) else []
    kit.save(top, NAME, (rows + [row(ev, len(rows) + 1)])[-KEEP:])
    return None


def report(top) -> str:
    rows = kit.load(top, NAME, [])
    return summary(rows if isinstance(rows, list) else [])


def selftest() -> int:
    top = kit.sandbox()
    stop = lambda text, agent=None: {"hook_event_name": "SubagentStop", "cwd": str(top),
                                     "last_assistant_message": text, **({"agent_id": agent} if agent else {})}
    bad = []
    bad += ["a stop was answered"] * (reply(stop("done\nkept: yes", "a1")) is not None)
    reply(stop("result 200 bytes long....................................................\nkept: yes", "a2"))
    reply(stop("kept: no", "a3"))
    rows = kit.load(top, NAME, [])
    bad += [f"{len(rows)} rows, not 3"] * (len(rows) != 3)
    bad += ["a 'kept: yes' line was not read"] * (rows[0]["kept"] is not True)
    bad += ["a 'kept: no' line was read as kept"] * (rows[2]["kept"] is not False)
    bad += ["a row with no kept line was read as kept"] * (kept("the report with no marker") is not False)
    bad += [f"summary said {summary(rows)!r}"] * (summary(rows) != "2 of 3 helpers kept a result (67%); "
                                                  f"{sum(r['bytes'] for r in rows) / 2:.0f} bytes per kept result")
    bad += ["a Bash call was counted"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                                  "cwd": str(top)}) is not None
                                           or len(kit.load(top, NAME, [])) != 3)
    bad += ["an empty history did not say so"] * (summary([]) != "no helper stops recorded")
    return kit.report("route.survival", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--report"]:
        print(report(kit.root({})))
        sys.exit(0)
    kit.run(reply)
