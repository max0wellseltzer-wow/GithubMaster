"""budget.stop: past the token limit in the meter's file, tell the session once to write its packet and stop.

    Stop, PreToolUse hook:  python -S -B .claude/hooks/budget_stop.py --hook
    python budget_stop.py --selftest

Reads .claude/state/price.json (budget.meter writes it: context_tokens) and the limit GHM_STOP_TOKENS (settings env;
unset or 0 = no limit, silent). Under the limit, or with no meter file, it says nothing: a task under its limit is never cut.
Past it: Stop sends the session back once with "write your packet, then stop"; PreToolUse adds one line of context once,
and never on Write/Edit/MultiEdit/NotebookEdit, so no write is stopped half way. It denies nothing. Once per session per
event, kept in the git folder (budget-stop.json). Built from the card's "a Stop and PreToolUse hook reads the meter's file".
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

WRITES = {"Write", "Edit", "MultiEdit", "NotebookEdit"}


def tokens(top: Path) -> int:
    try:
        return int(json.loads((top / ".claude" / "state" / "price.json").read_text(encoding="utf-8"))["context_tokens"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def reply(ev: dict, env: dict | None = None) -> dict | None:
    env, top = os.environ if env is None else env, kit.root(ev)
    try:
        limit = int(env.get("GHM_STOP_TOKENS") or 0)
    except ValueError:
        limit = 0
    name, used = ev.get("hook_event_name"), tokens(top)
    if limit < 1 or used <= limit or ev.get("stop_hook_active") or ev.get("tool_name") in WRITES:
        return None
    said, key = kit.load(top, "budget-stop.json"), f"{ev.get('session_id', '')}:{name}"
    if said.get(key):
        return None
    kit.save(top, "budget-stop.json", {**said, key: True})
    text = (f"budget.stop: the context is {used:,} tokens, past the limit of {limit:,}. Write the packet "
            "(what is done, what is next, the files) now and stop; a fresh session resumes from it.")
    return kit.block(text) if name == "Stop" else kit.context("PreToolUse", text)


def selftest() -> int:
    top = kit.sandbox()
    state = top / ".claude" / "state"
    state.mkdir(parents=True)

    def meter(n: int) -> None:
        (state / "price.json").write_text(json.dumps({"context_tokens": n}), encoding="utf-8")

    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), "session_id": "s", **kw}
    on = {"GHM_STOP_TOKENS": "1000"}
    bad = ["spoke with no meter file"] * (reply(ev("Stop"), on) is not None)
    meter(900)
    bad += ["spoke under the limit"] * (reply(ev("Stop"), on) is not None)
    meter(1500)
    bad += ["spoke with no limit set"] * (reply(ev("Stop"), {}) is not None)
    bad += ["spoke on a Write (would stop it half way)"] * (reply(ev("PreToolUse", tool_name="Write"), on) is not None)
    got = reply(ev("Stop"), on)
    bad += ["Stop past the limit did not block"] * (not got or got.get("decision") != "block" or "packet" not in got["reason"])
    bad += ["Stop said it twice"] * (reply(ev("Stop"), on) is not None)
    got = reply(ev("PreToolUse", tool_name="Bash"), on)
    bad += ["PreToolUse gave no context"] * (not got or "1,500" not in json.dumps(got))
    bad += ["PreToolUse said it twice"] * (reply(ev("PreToolUse", tool_name="Bash"), on) is not None)
    return kit.report("budget.stop", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
