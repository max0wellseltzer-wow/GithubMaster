"""reprofirst: a prompt that reports a fault gets the fault reproduced before the first code edit.

What it removes: the blind fix. "X fails on empty input, fix it" is answered by an edit straight away; nothing ever
showed the failure, so nothing can show the edit changed it, and a fix to the wrong cause reads as done. Here, by
code: a prompt that reports a fault (fix, bug, broken, fails, error, crash, wrong, regression, traceback ...) is
remembered for the session. Before the first edit to a code file after it, unless the session has already run
something (a check, an interpreter or runner), the edit is refused once: run the failing case first.
A prompt that already carries the failure (a pasted traceback or error output) is not held: the evidence is there.

Sibling of planfirst (evidence before the act, where planfirst is a plan before the act) and the mirror of
doneproof (doneproof wants a run after the last edit; reprofirst wants one before the first). Real control point:
PreToolUse `permissionDecision: "deny"` (https://code.claude.com/docs/en/hooks).

Escape: repeat the edit (it goes through). Once per prompt.
"""
import os
import re

from . import common
from .doneproof import CODE_EXT, EDITS, RUNS

NAME = "reprofirst"
ABOUT = "a prompt that reports a fault: the first code edit is refused once until something has run to show it"
FAULT = re.compile(r"\b(?:fix(?:es|ed)?|bug(?:gy|s)?|broken|break[s]?|fail(?:s|ing|ed|ure)?|errors?|crash(?:es|ing)?|"
                   r"wrong|regress(?:ion|ed)?|traceback|exception|hang[s]?|doesn'?t\s+work|not\s+working)\b", re.I)
CARRIED = re.compile(r"Traceback \(most recent call last\)|^\s*(?:\w+Error|\w+Exception|FAIL(?:ED)?|E\s{2,})\b[:\s]",
                     re.M)


def prompt(ev):
    text = (ev.prompt or "")[:20000]
    s = {"fault": True} if FAULT.search(text) and not CARRIED.search(text) else {}
    common.sess_save(ev.sid, NAME, s)
    return None


def _ran(ev, s) -> None:
    cmd = ev.cmd
    if cmd and s.get("fault") and not s.get("ran") and (common.CHECKS.search(cmd) or RUNS.search(cmd)):
        s["ran"] = True
        common.sess_save(ev.sid, NAME, s)


def post_tool(ev):
    _ran(ev, common.sess_load(ev.sid, NAME))
    return None


post_fail = post_tool


def pre_tool(ev):
    if ev.tool not in EDITS or getattr(ev, "agent", ""):  # a subagent works from its own ask, not the session's prompt
        return None
    path = str(ev.inp.get(EDITS[ev.tool]) or "")
    if os.path.splitext(path)[1].lower() not in CODE_EXT:
        return None
    s = common.sess_load(ev.sid, NAME)
    if not s.get("fault") or s.get("ran") or s.get("told"):
        return None
    s["told"] = True
    common.sess_save(ev.sid, NAME, s)
    return {"deny": "this prompt reports a fault, and nothing has run yet to show it. Before the first fix: run the "
                    "failing case (a test, or one line that triggers it) and read what it prints, so the fix can be "
                    "shown to change it. To edit anyway: repeat this edit."}


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})
