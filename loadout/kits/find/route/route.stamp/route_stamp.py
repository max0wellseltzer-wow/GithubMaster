"""route.stamp: Records the model and effort at each session start, and says one line when a resumed session differs.

    SessionStart hook (all sources):  python -S -B .claude/hooks/route_stamp.py --hook
    python -S -B .claude/hooks/route_stamp.py --selftest

Card 162, bred from route.ladder x model-at-resume-check (crossover: the ladder picks a setting and never records it; the
resume check records nothing at start; this stores and compares). The stamp is kept in the git folder through hookkit's
load/save, never in tracked files. On a resume, the stamp from the last start is compared with the model and effort the
event names; a difference is printed as one line (about 200 bytes), and every start rewrites the stamp. Silent otherwise.
Builds the core only: the model and effort come from the event's "model" and "effort" fields when Claude Code gives them;
when it does not, both read as "" and a resume is compared as "" against "". Cost every session: one hook run at start;
about 200 bytes printed only on a mismatch. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "route-stamp.json"


def setting(ev: dict) -> dict:
    return {"model": str(ev.get("model") or ""), "effort": str(ev.get("effort") or "")}


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    now, before = setting(ev), kit.load(top, NAME, {})
    kit.save(top, NAME, now)
    if ev.get("source") != "resume" or not before or before == now:
        return None
    text = (f"route.stamp: resumed on model {now['model'] or '?'} effort {now['effort'] or '?'}; the last start "
            f"was model {before.get('model') or '?'} effort {before.get('effort') or '?'}. Check it fits the job.")
    return kit.context("SessionStart", text)


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda source, model="opus", effort="high", name="SessionStart": {
        "hook_event_name": name, "source": source, "model": model, "effort": effort, "cwd": str(top)}
    bad = []
    bad += ["a first start was answered"] * (reply(ev("startup")) is not None)
    bad += ["a resume on the same model was answered"] * (reply(ev("resume")) is not None)
    got = reply(ev("resume", model="haiku"))
    bad += ["a resume on another model was silent"] * (got is None)
    bad += ["the mismatch line names no model"] * (got is None or "haiku" not in str(got) or "opus" not in str(got))
    bad += ["a clear start was answered"] * (reply(ev("clear", model="haiku")) is not None)
    bad += ["a Stop event was answered"] * (reply(ev("resume", name="Stop", model="sonnet")) is not None)
    bad += ["the stamp was not rewritten at start"] * (kit.load(top, NAME, {}).get("model") != "haiku")
    return kit.report("route.stamp", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
