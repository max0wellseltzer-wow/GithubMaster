"""offer: Deck's tool is named at the moment it would save work, once per session, in one line.

What it removes: sessions do not call tools they are not thinking of. On Max's PC, 14 days to 2026-12-06, 13 of the
15 tools every session is given were never called (deck lace uptake). A tool listed at start is forgotten by the
time it would help; a line at the moment it fits is read then. Each offer is said at most once per session and is
logged in DECK_HOME/lace/offers.jsonl, so `deck lace uptake` can say how often an offer was followed.

  recall   the prompt points back in time ("last time", "where were we", "pick up")   -> deck_recall / deck brief
  note     the prompt asks to keep something ("remember", "from now on", "don't forget") -> deck_note
  handoff  the prompt ends the work ("wrap up", "hand off", "stop here", "new session")   -> deck_handoff
  find     the third look-around call in a row (Grep, Glob, ls, find, cat, head) with no edit -> deck x find / outline
  run      a shell command that is a step of a saved string                                -> deck run NAME
  log      a git commit went through                                                        -> deck_log

Nothing is refused and no call is changed: each offer is one line of context. Escape: deck lace off offer.
Source: just-in-time help (a tool tip at the point of need, not a manual at the door).
"""
import json
import os
import re
import time

from . import common, path

NAME = "offer"
ABOUT = "names the right Deck tool at the moment it would save work (recall, note, handoff, find, run), once per session"
FIND_AFTER = 3
HANDOFF_MAX = 300  # a prompt that ends the work is short: "wrap up", "stop here, new session tomorrow"
LOOK_TOOLS = ("Grep", "Glob", "LS")
LOOK_CMD = re.compile(r"^\s*(?:ls|dir|find|tree|cat|head|tail|grep|rg|Get-ChildItem|Get-Content|Select-String|sed\s+-n)\b")
DECK_CMD = re.compile(r"(?:^|[\s;&|])(?:deck(?:\.exe)?|-m\s+deck)\s")
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
PROMPTS = (
    ("handoff", re.compile(r"\b(?:wrap(?:ping)? (?:it )?up|hand ?off|stop (?:here|for (?:now|today))|"
                           r"(?:new|next|fresh) session|continue (?:later|tomorrow)|call it a day)\b", re.I),
     "deck offer: to leave this for the next session, `deck_handoff text=\"Done: ... Left: ... Watch: ...\"` "
     "(or `deck handoff TEXT`): the next session's brief starts with it."),
    ("recall", re.compile(r"\b(?:last time|previous(?:ly)?|earlier session|we (?:did|tried|decided)|where (?:were|are) "
                          r"we|pick (?:it )?up|left off|what(?:'s| is) next|remind me)\b", re.I),
     "deck offer: earlier sessions' notes, handoffs and episodes are one call away: `deck_recall words=\"...\"` "
     "(or `deck recall WORDS`); where things stand: `deck_brief`."),
    ("note", re.compile(r"\b(?:remember (?:that|this)|don'?t forget|from now on|note that|keep in mind|for next time|"
                        r"always use|never use)\b", re.I),
     "deck offer: to keep this for every later session, `deck_note key=\"...\" text=\"...\"` (or "
     "`deck note KEY TEXT`); a note on an existing key is a revision."),
)
FIND_TEXT = ("deck offer: {n} look-around calls in a row. One call does it: `deck x find WORDS [--in DIR]` (names, "
             "then definitions, then lines), `deck x outline FILE`, `deck x show FILE NAME`, `deck x map DIR`.")
LOG_TEXT = ("deck offer: committed. One line for every session and the user: `deck_log text=\"...\"` (or `deck log TEXT`); "
            "what changed and why, not the diff.")
RUN_TEXT = "deck offer: this command is step {i} of the saved string `{name}`: `deck run {name}` runs the whole list " \
           "and prints one line per step."


def _say(ev, key: str, text: str):
    s = common.sess_load(ev.sid, NAME)
    said = s.setdefault("said", [])
    if key in said:
        return None
    said.append(key)
    common.sess_save(ev.sid, NAME, s)
    try:
        with open(path("offers.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "sid": ev.sid[:36], "offer": key}) + "\n")
    except OSError:
        pass
    return {"context": text}


def prompt(ev):
    p = ev.prompt.strip()
    if not p or p.startswith("?"):
        return None
    for key, rx, text in PROMPTS:
        if rx.search(p):
            if key == "handoff" and (len(p) > HANDOFF_MAX or not common.sess_load(ev.sid, NAME).get("edits")):
                continue  # PC, 2 days: said 107, followed 9. A long prompt names handoffs as a topic, and a
                # session that changed no file has nothing to hand off.
            return _say(ev, key, text)
    return None


def _strings() -> list:
    """(name, [steps]) of the saved strings: deck's own and this PC's. Read with tomllib, no Deck import."""
    try:
        import tomllib
    except ImportError:
        return []
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = []
    for d in (os.path.join(here, "strings"), path("..", "strings")):
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for n in names:
            if not n.endswith(".toml"):
                continue
            try:
                with open(os.path.join(d, n), "rb") as f:
                    steps = tomllib.load(f).get("steps") or []
            except (OSError, ValueError):
                continue
            out.append((n[:-5], [s.strip() for s in steps if isinstance(s, str) and s.strip()]))
    return out


def post_tool(ev):
    s = common.sess_load(ev.sid, NAME)
    if ev.tool in EDITS:
        s["looks"] = 0
        s["edits"] = int(s.get("edits") or 0) + 1
        common.sess_save(ev.sid, NAME, s)
        return None
    cmd = common.strip_cd(ev.cmd)[1].strip() if ev.cmd else ""
    if cmd and re.search(r"\bgit\s+commit\b", cmd) and "nothing to commit" not in ev.text_out():
        s["edits"] = int(s.get("edits") or 0) + 1  # work to hand off, as an edit is
        common.sess_save(ev.sid, NAME, s)
        return _say(ev, "log", LOG_TEXT)
    if cmd:
        for name, steps in _strings():
            if cmd in steps and len(steps) > 1:
                return _say(ev, "run:" + name, RUN_TEXT.format(i=steps.index(cmd) + 1, name=name))
    look = ev.tool in LOOK_TOOLS or bool(cmd and LOOK_CMD.match(cmd) and not DECK_CMD.search(cmd))
    if not look:
        if s.get("looks"):
            s["looks"] = 0
            common.sess_save(ev.sid, NAME, s)
        return None
    s["looks"] = int(s.get("looks") or 0) + 1
    common.sess_save(ev.sid, NAME, s)
    if s["looks"] >= FIND_AFTER:
        return _say(ev, "find", FIND_TEXT.format(n=s["looks"]))
    return None
