"""drift: a session whose last writes are all notes, plans and handoffs, and none to the work itself, is told once.

Removes accreted meta-work: a session writes a plan, then notes on the plan, then a status file, and the deliverable
does not move. Each of those turns re-reads the whole context.

Source: Max's HARNESS_COMPENDIUM part 2 (goal-drift detector): tag each action OBJECT (changes the deliverable) or
META (notes, plans, harness files); alarm on 3 META in a row, or when OBJECT falls under 1 in 4 of the last 12.
Here by code: an Edit/Write/NotebookEdit is META when its path is a notes/plans/handoff/scratch file or under .claude/,
and OBJECT otherwise; `deck note|log|handoff|plan` and `fz.py` in Bash are META. Reads and searches count neither.

Setting: streak (3). The note comes once per streak; an OBJECT write resets it.
"""
import re

from . import common, setting

NAME = "drift"
ABOUT = "a session whose last writes are all notes/plans/handoffs (none to the work) is told once"
META_PATH = re.compile(r"(?:^|[\\/])(?:notes?|plans?|handoffs?|scratch|drafts?|todo|ideas|memory|\.claude)(?:[\\/]|$)"
                       r"|(?:^|[\\/])[^\\/]*(?:PLAN|NOTES?|TODO|HANDOFF|IDEAS|BRAINSTORM|STATUS|SCRATCH|JOURNAL)"
                       r"[^\\/]*\.(?:md|txt)$", re.I)
META_CMD = re.compile(r"(?:^|[\s;&|])(?:deck\s+(?:note|log|handoff|plan|idea|seed)\b|python[\d.]*\s+\S*fz\.py)")
EDITS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}


def kind(tool: str, inp: dict) -> str:
    """'meta', 'object' or '' (neither)."""
    if tool in EDITS:
        return "meta" if META_PATH.search(str(inp.get(EDITS[tool]) or "")) else "object"
    if tool == "Bash" and META_CMD.search(str(inp.get("command") or "")):
        return "meta"
    return ""


def post_tool(ev):
    k = kind(ev.tool, ev.inp if isinstance(ev.inp, dict) else {})
    if not k:
        return None
    s = common.sess_load(ev.sid, NAME)
    last = (s.get("last") or [])[-11:] + [k]
    streak = 0 if k == "object" else int(s.get("streak") or 0) + 1
    told = bool(s.get("told")) and k != "object"
    s.update(last=last, streak=streak, told=told)
    out = None
    want = int(setting(NAME, "streak", 3))
    low = len(last) >= 12 and last.count("object") * 4 < len(last)
    if not told and (streak >= want or (low and k == "meta")):
        s["told"] = True
        out = {"context": f"deck drift: your last {streak} writes were notes, plans or handoffs and none moved the "
                          f"work itself ({last.count('object')} of your last {len(last)} writes did). "
                          "Go back to the deliverable, or say why the meta work is the job."}
    common.sess_save(ev.sid, NAME, s)
    return out


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})


def compact(ev):
    forget(ev.sid)
    return None
