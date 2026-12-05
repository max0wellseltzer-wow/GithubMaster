"""A session can be given a time box: `timebox: <minutes>` starts it, and when it runs out every prompt says to wrap up.

    UserPromptSubmit hook:  python -S -B .claude/hooks/timebox_minutes.py
    python timebox_minutes.py --selftest

`timebox: 30` starts a box for this session (start time and minutes, kept per session_id in the git folder as
timebox-minutes.json) and confirms it. `timebox: off` ends it. After that: within the box, every 5th prompt says
the minutes left; once the time has passed, every prompt says so and what to do (commit, RESULT / FILES / OPEN,
stop). Silent in a session with no box.
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402

STATE = "timebox-minutes.json"
SET = re.compile(r"^\s*timebox:\s*(\d+|off)\b", re.I)
EVERY = 5      # prompts between "minutes left" notes


def reply(ev: dict) -> dict | None:
    top, sid, said = kit.root(ev), str(ev.get("session_id") or "-"), kit.prompt(ev)
    boxes = kit.load(top, STATE)
    box, ask = boxes.get(sid), SET.match(said)
    if ask and ask.group(1).lower() == "off":
        boxes.pop(sid, None)
        kit.save(top, STATE, boxes)
        return kit.context("UserPromptSubmit", "[timebox] Off.")
    if ask:
        boxes[sid] = {"start": time.time(), "minutes": int(ask.group(1)), "prompts": 0}
        kit.save(top, STATE, boxes)
        return kit.context("UserPromptSubmit", f"[timebox] Started: {ask.group(1)} minutes from now.")
    if not box:
        return None
    box["prompts"] += 1
    kit.save(top, STATE, boxes)
    left = box["minutes"] - (time.time() - box["start"]) / 60
    if left <= 0:
        return kit.context("UserPromptSubmit", f"[timebox] {box['minutes']} minutes are up ({int(-left)} over). "
                           "Wrap up: commit what works, write RESULT / FILES / OPEN, and stop.")
    if box["prompts"] % EVERY == 0:
        return kit.context("UserPromptSubmit", f"[timebox] {int(left) + 1} minutes left of {box['minutes']}.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    ask = lambda p, sid="s1": ((reply({"prompt": p, "cwd": str(top), "session_id": sid}) or {})
                               .get("hookSpecificOutput", {})).get("additionalContext", "")
    bad = ["spoke with no box"] * bool(ask("hello"))
    bad += ["start not confirmed"] * ("Started: 10" not in ask("timebox: 10"))
    bad += ["other session boxed"] * bool(ask("hello", "s2"))
    texts = [ask("work") for _ in range(5)]
    bad += ["every 5th did not say minutes left"] * ("[timebox] 10 minutes left of 10." not in texts[4] or any(texts[:4]))
    boxes = kit.load(top, STATE)
    boxes["s1"]["start"] -= 13 * 60
    kit.save(top, STATE, boxes)
    over = ask("more")
    bad += ["time up not said"] * ("10 minutes are up (3 over)" not in over or "RESULT / FILES / OPEN" not in over)
    bad += ["off not confirmed"] * ("Off" not in ask("timebox: off"))
    bad += ["spoke after off"] * bool(ask("more"))
    bad += ["uppercase TIMEBOX not started"] * ("Started: 7" not in ask("TIMEBOX: 7", "s4"))
    bad += ["uppercase OFF not ended"] * ("Off" not in ask("TIMEBOX: OFF", "s4"))
    ask("timebox: 10", "s3")
    boxes = kit.load(top, STATE)
    now = time.time()
    boxes["s3"]["start"] = now - 600
    kit.save(top, STATE, boxes)
    real = time.time
    time.time = lambda: now
    try:
        zero = ask("x", "s3")
    finally:
        time.time = real
    bad += ["exactly zero left not up"] * ("10 minutes are up (0 over)" not in zero)
    return kit.report("TIMEBOX MINUTES", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
