"""planfirst: a prompt with several separate asks gets its plan written before the first edit, so no ask is dropped.

What it removes: the dropped ask. A prompt that lists four things ("1. fix X 2. add Y 3. update the README 4. add a
test") is started at item 1, and item 3 is never done; Max finds out later and pays for another round. Here, by code:
a prompt with at least `min_asks` (3) list items (numbered "1." / "1)" / "(1)" or bulleted "-", "*", "•") is
remembered for the session. Before the first Edit/Write/MultiEdit/NotebookEdit after it, unless the session has
already written a plan (a TodoWrite / TaskCreate call, or a reply with at least that many numbered or bulleted lines
since the prompt), the edit is refused once with the count of asks and the way through.

Source: L. Wang et al., "Plan-and-Solve Prompting" (arXiv 2305.04091, 2023): "to address the missing-step errors",
first devise a plan that divides the task into subtasks, then carry them out. Here the plan is enforced at the one
moment it matters, by
Claude Code's PreToolUse `permissionDecision: "deny"` (https://code.claude.com/docs/en/hooks), and costs nothing on a
prompt with fewer asks.

Escape: repeat the edit (it goes through), or write the plan. Once per prompt. Setting: lace_planfirst.min_asks (3).
"""
import json
import os
import re

from . import common, setting

NAME = "planfirst"
ABOUT = "a prompt with 3+ listed asks: the first edit is refused once until the asks are written as steps"
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
PLAN_TOOLS = ("TodoWrite", "TaskCreate", "TaskUpdate")
ITEM = re.compile(r"^[ \t]*(?:\d{1,2}[.)]|\(\d{1,2}\)|[-*•])[ \t]+\S", re.M)
INLINE = re.compile(r"(?:^|\s)\(?(\d{1,2})[.)]\s+\S")


def asks(prompt: str) -> int:
    """How many separate asks a prompt lists: list lines, else inline "1) ... 2) ... 3) ..." numbering."""
    text = re.sub(r"```.*?```", " ", (prompt or "")[:20000], flags=re.S)  # capped: a hook must stay fast
    n = len(ITEM.findall(text))
    if n:
        return n
    nums = [int(x) for x in INLINE.findall(text)]
    run = 0
    for i, k in enumerate(nums):  # count 1, 2, 3 ... in order, so "version 2. then" is not an ask list
        if k == run + 1:
            run = k
    return run


def _planned_in_text(transcript: str, need: int) -> bool:
    """A reply since the last prompt has at least `need` list lines (a plan written as text)."""
    if not transcript:
        return False
    try:
        with open(transcript, "rb") as f:
            f.seek(max(os.path.getsize(transcript) - (1 << 20), 0))
            raw = f.read().decode("utf-8", "replace")
    except OSError:
        return False
    best = 0
    for ln in raw.splitlines():
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict):
            continue
        c = msg.get("content")
        if row.get("type") == "user" and (isinstance(c, str) or (isinstance(c, list) and any(
                isinstance(p, dict) and p.get("type") == "text" for p in c))):
            best = 0  # a new prompt: plans written before it do not count
            continue
        if row.get("type") == "assistant" and isinstance(c, list):
            for p in c:
                if isinstance(p, dict) and p.get("type") == "text":
                    best = max(best, len(ITEM.findall(str(p.get("text") or "")[:20000])))
    return best >= need


def prompt(ev):
    n = asks(ev.prompt)
    want = int(setting(NAME, "min_asks", 3))
    common.sess_save(ev.sid, NAME, {"asks": n} if n >= want else {})
    return None


def post_tool(ev):
    if ev.tool in PLAN_TOOLS:
        s = common.sess_load(ev.sid, NAME)
        if s.get("asks"):
            s["planned"] = True
            common.sess_save(ev.sid, NAME, s)
    return None


def pre_tool(ev):
    if ev.tool not in EDITS or getattr(ev, "agent", ""):  # a subagent works from its own ask, not the session's prompt
        return None
    s = common.sess_load(ev.sid, NAME)
    n = int(s.get("asks") or 0)
    if not n or s.get("planned") or s.get("told"):
        return None
    s["told"] = True
    if _planned_in_text(ev.transcript, min(n, int(setting(NAME, "min_asks", 3)))):
        s["planned"] = True
        common.sess_save(ev.sid, NAME, s)
        return None
    common.sess_save(ev.sid, NAME, s)
    return {"deny": f"this prompt lists {n} separate asks. Before the first edit, write them as steps (TodoWrite, or one "
                    "numbered line per ask with the check that will show it is done), so none is dropped. "
                    "To edit anyway: repeat this edit."}


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})
