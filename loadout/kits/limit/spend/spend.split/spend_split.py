"""spend.split: Splits the budget into a main cap and a probe cap; counts Task spend against the probe cap.

    SessionStart hook (startup):  python -S -B .claude/hooks/spend_split.py --hook     prints the two caps
    PreToolUse hook (Task):       same script; adds the call's prompt tokens (bytes/4) to the probe total, denies
                                  a Task call that would pass the probe cap
    python spend_split.py --selftest

scratch/spend/split.json {"total": 500000, "main": 80} is Max's to set; absent it is 500000 tokens, 80/20. The main
share is never cut below 80 (a lower figure is read as 80). The probe total lives in the git folder per session.
Builds the core only: probe spend is the Task prompt's bytes/4, not the subagent's own usage.
Why: card 124, bred from brain `prompt-portfolio-budget` x budget.cap: the cap alone is one number; the split fixes
what is for the hard question and what for cheap probes.
Cost every session: about 120 bytes at start; one hook run per Task call.
Measured: not measured. Dies if probes stay under their cap on 10 sessions without the hook.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CONF = Path("scratch") / "spend" / "split.json"
STATE = "spend-split.json"


def caps(top: Path) -> tuple[int, int, int]:
    try:
        conf = json.loads((top / CONF).read_text(encoding="utf-8"))
        total, main = int(conf.get("total", 500000)), int(conf.get("main", 80))
    except (OSError, ValueError, TypeError, AttributeError):
        total, main = 500000, 80
    main = min(100, max(80, main))
    return total, total * main // 100, total - total * main // 100


def reply(ev: dict) -> dict | None:
    top, name = kit.root(ev), ev.get("hook_event_name")
    total, main, probe = caps(top)
    if name == "SessionStart":
        return kit.context(name, f"spend.split: main cap {main} tokens, probe cap {probe} (of {total}).")
    if name != "PreToolUse" or ev.get("tool_name") != "Task":
        return None
    state = kit.load(top, STATE)
    if state.get("sid") != ev.get("session_id"):
        state = {"sid": ev.get("session_id"), "probe": 0}
    cost = len(json.dumps(ev.get("tool_input") or {}).encode("utf-8")) // 4
    if state["probe"] + cost > probe:
        return kit.deny(f"spend.split: probes used {state['probe']} of {probe} tokens; this Task needs {cost}. "
                        f"Do it in the main thread or raise probe share in scratch/spend/split.json.")
    state["probe"] += cost
    kit.save(top, STATE, state)
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), "session_id": "s1", **kw}
    task = lambda n: ev("PreToolUse", tool_name="Task", tool_input={"prompt": "p" * n})
    bad = []
    out = reply(ev("SessionStart"))
    bad += ["start line lacks the default 400000/100000 split"] * (
        not out or "main cap 400000 tokens, probe cap 100000" not in json.dumps(out))
    (top / CONF).parent.mkdir(parents=True)
    (top / CONF).write_text(json.dumps({"total": 10000, "main": 50}), encoding="utf-8")
    bad += ["main cut below 80%"] * (caps(top) != (10000, 8000, 2000))
    bad += ["a small Task was refused"] * (reply(task(2000)) is not None)           # 500 tokens of 2000
    bad += ["probe total not kept"] * (not 500 <= kit.load(top, STATE).get("probe", 0) < 520)
    refused = reply(task(8000))                                                      # 2000 more: over the cap
    bad += ["a Task past the probe cap was allowed"] * (not refused or "deny" not in json.dumps(refused))
    bad += ["a new session kept the old total"] * (reply({**task(2000), "session_id": "s2"}) is not None)
    bad += ["spoke on a Read"] * (reply(ev("PreToolUse", tool_name="Read", tool_input={})) is not None)
    return kit.report("spend.split", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
