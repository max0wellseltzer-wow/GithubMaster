"""spend.subagent: Adds subagent result bytes to a total and prints a stop note at a limit.

    PostToolUse hook (Task):  python -S -B .claude/hooks/spend_subagent.py --hook
    python spend_subagent.py --selftest

Each Task result's bytes are added to scratch/spend/sub.json {"bytes", "calls", "limit"}; limit defaults to 40000
bytes (edit the file to change it). At or over the limit the hook adds one line to that result's context: stop
launching subagents or ask for shorter results. Under the limit it is silent. Builds the core only: bytes of the
result as the hook sees it, not tokens, and no abort (the note only asks).
Why: card 126, bred from budget.count x budget.stop; neither parent sees what subagents return to the main thread.
Cost every session: 0 at start; one hook run per Task call.
Measured: not measured. Dies if the main meter already includes the figure.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("scratch") / "spend" / "sub.json"
LIMIT = 40000


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse" or ev.get("tool_name") != "Task":
        return None
    path = kit.root(ev) / FILE
    try:
        sub = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sub = {}
    got = ev.get("tool_response")
    size = len((got if isinstance(got, str) else json.dumps(got)).encode("utf-8")) if got is not None else 0
    sub = {"limit": LIMIT, **sub, "bytes": int(sub.get("bytes", 0)) + size, "calls": int(sub.get("calls", 0)) + 1}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sub), encoding="utf-8")
    if sub["bytes"] >= sub["limit"]:
        return kit.context("PostToolUse", f"spend.subagent: subagents returned {sub['bytes']} bytes in "
                           f"{sub['calls']} calls (limit {sub['limit']}). Stop launching them or ask for shorter results.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, name="Task": {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": name, "tool_response": text}
    bad = []
    bad += ["spoke under the limit"] * (reply(ev("a" * 1000)) is not None)
    bad += ["sum wrong"] * (json.loads((top / FILE).read_text())["bytes"] != 1000)
    (top / FILE).write_text(json.dumps({"bytes": 1000, "calls": 1, "limit": 3000}), encoding="utf-8")
    bad += ["spoke before the limit"] * (reply(ev("b" * 1500)) is not None)
    note = reply(ev("c" * 1000))
    bad += ["no stop note at the limit"] * (not note or "3500 bytes" not in json.dumps(note))
    sub = json.loads((top / FILE).read_text())
    bad += ["calls or bytes not summed"] * (sub["bytes"] != 3500 or sub["calls"] != 3)
    before = (top / FILE).read_text()
    bad += ["counted a Read"] * (reply(ev("d" * 9000, "Read")) is not None or (top / FILE).read_text() != before)
    return kit.report("spend.subagent", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
