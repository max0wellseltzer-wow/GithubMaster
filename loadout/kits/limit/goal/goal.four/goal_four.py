"""goal.four: a prompt that starts `ramble:` is told which of the four questions it left open, once per session.

    UserPromptSubmit hook:  python -S -B .claude/hooks/goal_four.py --hook
    python goal_four.py --selftest

A spoken ramble (the microphone, 10 minutes of talk) carries the idea but rarely says when the work is done. Four
questions turn it into a brief: the outcome (what it is for), the output (what it looks like), done (what finishes
it) and good enough (where polish stops); a fifth narrows it: if it could do one thing well, which. A prompt that
starts `ramble:` is read for each with a few plain phrases; when two or more are missing the session is told which,
and to answer them in its plan or ask the owner, one question each. Length alone is no sign of a ramble: a clear long
task and a pasted error log were both called one (2026-12-24), so only the owner's word starts it.
When done is open, the answer is pointed at goal.line's form (`goal: <one line> | done: <command>`), which
holds the goal through compactions: this asks, goal.line keeps. Silent on every other prompt, on a ramble that answers them, and after it has spoken once this session.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "goal-four.json"
QUESTIONS = {
    "outcome": ("what it is for: the outcome once it exists",
                r"\b(outcome|so that|in order to|the point is|goal is|end result|want (people|users|them|visitors) to)\b"),
    "output": ("what it looks like: the thing handed over (a page, a file, an app, a report)",
               r"\b(look(s)? like|output|format|deliverable|should be an?|one[- ]page|landing page|a (site|website|app|script|tool|report|deck))\b"),
    "done": ("what counts as done: the check that finishes it",
             r"\b(done when|done is|finished when|definition of done|(ship|shipped|live) when|complete when|acceptance|it works when)\b"),
    "enough": ("what is good enough: where polish stops",
               r"\b(good enough|mvp|minimum|v1|first pass|rough|polish later|no need to|doesn'?t have to be)\b"),
    "one": ("the one thing: if it could do only one thing well, which",
            r"\b(one thing|only (do|needs? to)|above all|most important|the core|main job)\b"),
}


def gaps(text: str) -> list:
    """The questions a prompt leaves open, by name, in the order of QUESTIONS."""
    low = text.lower()
    return [name for name, (_, pattern) in QUESTIONS.items() if not re.search(pattern, low)]


def reply(ev: dict) -> dict | None:
    text = kit.prompt(ev).strip()
    if not text.lower().startswith("ramble:"):
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    seen = kit.load(top, STATE)
    if sid and seen.get("session") == sid:
        return None
    missing = gaps(text)
    if len(missing) < 2:
        return None
    kit.save(top, STATE, {"session": sid})
    lines = [f"  - {QUESTIONS[name][0]}" for name in missing]
    return kit.context("UserPromptSubmit", "[goal.four] This ramble leaves open:\n" + "\n".join(lines) +
                       "\nAnswer each in one line at the top of your plan, or ask the owner (one short question each), "
                       "before building." + (" Then fence the session with goal.line's form: "
                       "`goal: <one line> | done: <command>`." if "done" in missing else ""))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, sid="s1": {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": text, "session_id": sid}
    filler = " ".join(["we", "could", "make", "it", "glow", "and", "feel", "fast"] * 16)
    bad = ["spoke on a short prompt"] * (reply(ev("build me a site")) is not None)
    bad += ["called a long clear task, or a pasted log, a ramble"] * (reply(ev("Fix the parser in src/a.py. " + filler, "s0")) is not None)
    bad += ["spoke on a slash command"] * (reply(ev("/plan " + filler)) is not None)
    said = reply(ev("ramble: I want a website for a band. " + filler))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["missed the open questions"] * (not ("what counts as done" in text and "good enough" in text))
    bad += ["named an answered one"] * ("looks like" in text)
    bad += ["did not point at goal.line"] * ("`goal: <one line> | done: <command>`" not in text)
    bad += ["spoke twice in a session"] * (reply(ev("ramble: I want a website. " + filler)) is not None)
    whole = ("ramble: the outcome is more sign-ups so that runners reserve one. It should be a one-page site. "
             "Done when it is live on a link. A first pass is good enough. The one thing: reserve.")
    bad += ["spoke on a ramble that answers them"] * (reply(ev(whole, "s2")) is not None)
    bad += ["silent on a short ramble: prompt"] * (reply(ev("ramble: a site for a band", "s3")) is None)
    return kit.report("goal.four", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
