"""askcover: a reply that stops while a file the prompt's list named was never written, and is not explained, goes back.

What it removes: the dropped deliverable. planfirst makes the asks into steps before the first edit; this checks
the far end. A prompt that lists asks ("1. ... q1.py", "- update README.md") names its deliverables; at Stop, a
named file this session neither wrote nor edited, and that the last reply does not mention by name, means an ask
was dropped or skipped in silence. The session is sent back once with the names.
Only file names inside list items count (numbered or bulleted lines), so a file mentioned in passing is not a
deliverable. A reply that names the file (to say it needed no change, or why it was skipped) passes.

Sibling of planfirst (the same asks, checked at the end instead of the start) and of doneproof (a claim checked
against the record). Real control point: Stop `decision: "block"` (https://code.claude.com/docs/en/hooks).

Escape: write the file, or name it in the reply with the reason; a repeat Stop goes through. Once per prompt.
"""
import os
import re

from . import common
from .doneproof import EDITS
from .planfirst import ITEM

NAME = "askcover"
ABOUT = "at Stop, a file the prompt's list named that was never written and the reply does not mention goes back once"
LINE = re.compile(r"^[ \t]*(?:\d{1,2}[.)]|\(\d{1,2}\)|[-*•])[ \t]+(.*)$", re.M)
FILE = re.compile(r"(?<![\w-])([\w-]{1,80}\.[A-Za-z]\w{0,5})\b")


def wanted(prompt: str) -> list:
    """File names named inside the prompt's list items, in order, once each."""
    text = re.sub(r"```.*?```", " ", (prompt or "")[:20000], flags=re.S)
    if len(ITEM.findall(text)) < 2:
        return []
    out = []
    for item in LINE.findall(text):
        for f in FILE.findall(item):
            if not re.fullmatch(r"\d+\.\d+", f) and f.lower() not in out:  # 2.5 is a number, not a file
                out.append(f.lower())
    return out[:30]


def prompt(ev):
    want = wanted(ev.prompt)
    common.sess_save(ev.sid, NAME, {"want": want} if want else {})
    return None


def post_tool(ev):
    if ev.tool in EDITS:
        s = common.sess_load(ev.sid, NAME)
        if s.get("want"):
            name = os.path.basename(str(ev.inp.get(EDITS[ev.tool]) or "")).lower()
            if name in s["want"]:
                s["done"] = sorted(set(s.get("done") or []) | {name})
                common.sess_save(ev.sid, NAME, s)
    return None


def stop(ev):
    if ev.again:
        return None
    s = common.sess_load(ev.sid, NAME)
    if not s.get("want") or s.get("told"):
        return None
    said = (ev.last_words or "")[-20000:].lower()
    missing = [f for f in s["want"] if f not in (s.get("done") or []) and f not in said]
    if not missing:
        return None
    s["told"] = True
    common.sess_save(ev.sid, NAME, s)
    return {"block": f"deck askcover: the prompt's list named {', '.join(missing[:8])}, and this session neither wrote "
                     "it nor says why in the reply. Do that ask now, or name the file in the reply with why it needs "
                     "no change."}


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})
