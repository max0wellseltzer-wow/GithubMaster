"""cache.gap: Says once a prompt starts after the prompt cache window has lapsed since the last Stop.

    Stop hook:             python -S -B .claude/hooks/cache_gap.py --hook    stores the time of the Stop
    UserPromptSubmit hook: python -S -B .claude/hooks/cache_gap.py --hook    one line `gap 7m: cache cold` past the window
    python cache_gap.py --selftest

The window is WINDOW seconds (300, the five-minute prompt cache). The stored time is in the git folder through hookkit's
save, never tracked. Silent when the gap is under the window, and silent on the first prompt of a repo, which has no Stop
to measure from. The line is added to what the session reads, so it costs no extra model call.
Why: card 151 (bred from `cache.keep` x `timebox.minutes`, heterosis): keep pings to hold the cache; this child only
measures the idle gap and says plainly when the window has lapsed. Its kill test (card): it dies if its lapse call
disagrees with the usage record on 3 of 20 prompts. Not measured yet.
Cost every session: one line only on a lapse; one hook run per prompt and per stop. Stdlib only.
Measured: not measured.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

WINDOW = 300
STATE = "cache-gap.json"
CLOCK = time.time            # the selftest replaces this to run without waiting


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "Stop":
        kit.save(top, STATE, {"stop": CLOCK()})
        return None
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    stop = kit.load(top, STATE, {}).get("stop")
    if stop is None:
        return None
    gap = CLOCK() - float(stop)
    if gap < WINDOW:
        return None
    return kit.context("UserPromptSubmit", f"gap {int(gap // 60)}m: cache cold")


def selftest() -> int:
    global CLOCK
    top = kit.sandbox()
    ev = lambda name: {"hook_event_name": name, "cwd": str(top), "prompt": "hi"}   # noqa: E731
    bad, real = [], CLOCK
    try:
        CLOCK = lambda: 1000.0
        reply(ev("Stop"))
        CLOCK = lambda: 1100.0
        bad += ["a prompt under the window was reported"] * (reply(ev("UserPromptSubmit")) is not None)
        CLOCK = lambda: 1000.0 + 7 * 60
        got = reply(ev("UserPromptSubmit"))
        text = got["hookSpecificOutput"]["additionalContext"] if got else ""
        bad += [f"a lapse of 7 minutes said {text!r}"] * (text != "gap 7m: cache cold")
        bad += ["a lapse was not a context line"] * (not got or got["hookSpecificOutput"]["hookEventName"]
                                                    != "UserPromptSubmit")
        fresh = kit.sandbox()
        CLOCK = lambda: 5000.0
        bad += ["a first prompt with no Stop was reported"] * (reply({"hook_event_name": "UserPromptSubmit",
                                                                      "cwd": str(fresh)}) is not None)
    finally:
        CLOCK = real
    return kit.report("cache.gap", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
