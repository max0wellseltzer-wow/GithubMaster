"""spend.halfway: one line, once a session, when half the budget is gone.

    PostToolUse hook, matcher *:  python -S -B .claude/hooks/spend_halfway.py --hook
    python spend_halfway.py --selftest

Card 139 (bred: budget.thermostat x budget.stop, meiosis; neither piece exists in this checkout, so this builds the core
only: the 50% trigger and one note). The cap is GHM_SPEND_CAP in input-token equivalents (default 3000000; cache read
0.1, write 1.25 / 2, output 5, budget.bill's units). On a tool call it prices the transcript (budget.bill's reader,
copied beside it); the first time the spend reaches half the cap it writes a flag (the session id, in the git folder,
never tracked) and adds one context line. Then it is silent for that session. Cost every session: 0 at start; one hook
run a tool call that reads the transcript. Measured: not measured. Standard library only.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "budget" / "budget.bill")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import bill  # noqa: E402

FLAG = "spend-halfway.json"


def cap() -> float:
    try:
        value = float(os.environ.get("GHM_SPEND_CAP", ""))
    except ValueError:
        return 3_000_000.0
    return value if value > 0 else 3_000_000.0


def spent(path: str) -> float:
    try:
        return bill.units(bill.add([bill.turn_of(r) for r in bill.requests(Path(path))]), 5.0)
    except (OSError, ValueError):
        return 0.0


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse" or not ev.get("transcript_path"):
        return None
    top, who = kit.root(ev), str(ev.get("session_id") or "session")
    if kit.load(top, FLAG, {}).get("session") == who:
        return None
    now = spent(ev["transcript_path"])
    if now < cap() / 2:
        return None
    kit.save(top, FLAG, {"session": who})
    return kit.context("PostToolUse", f"[spend.halfway] half the budget is gone: {round(now)} of {round(cap())}.")


def selftest() -> int:
    import json
    top = kit.sandbox()
    path = top / "t.jsonl"
    use = lambda n: json.dumps({"type": "assistant", "message": {"id": f"m{n}", "model": "x", "usage": {"input_tokens": 100}}})
    ev = {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": "s1", "transcript_path": str(path)}
    os.environ["GHM_SPEND_CAP"] = "1000"
    path.write_text(use(1) + "\n", encoding="utf-8")
    bad = ["spoke under half"] * (reply(ev) is not None)
    path.write_text("\n".join(use(n) for n in range(5)) + "\n", encoding="utf-8")
    bad += ["no line at half"] * (reply(ev) is None)
    bad += ["said it twice"] * (reply(ev) is not None)
    bad += ["silent for a new session failed"] * (reply({**ev, "session_id": "s2"}) is None)
    bad += ["spoke with no transcript"] * (reply({"hook_event_name": "PostToolUse", "cwd": str(top)}) is not None)
    return kit.report("spend.halfway", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
