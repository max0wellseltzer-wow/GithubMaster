"""think: the reasoning dial, per call. Reasoning is turned up for hard asks and down for routine ones.

Step-by-step thinking pays on a hard bug and is waste on "list the files". sense.difficulty reads each ask:
  routine  -> effort low     (thinking near off)
  standard -> effort medium
  hard     -> effort high
Deck's own model calls (deck cascade, the gateway) take this effort per call (`claude -p --effort`). A Claude Code
session's effort is Max's to change (a change empties the prompt cache, so it costs a full re-read), so for a session
this brace only tells Max, in a line the model never sees: a hard ask on low or medium effort, or a routine one on
xhigh or max. Once per session per direction, so it never nags.
"""
import json

from . import path, sense

NAME = "think"
ABOUT = "reasoning effort per call: low for routine asks, high for hard ones; tells the user when a session's effort mismatches"
EFFORT = {"routine": "low", "standard": "medium", "hard": "high"}


def effort_for(text: str) -> str:
    return EFFORT[sense.difficulty(text)["tier"]]


def _said_path():
    return path("think_said.json")


def _once(sid: str, way: str) -> bool:
    try:
        with open(_said_path(), encoding="utf-8") as f:
            said = json.load(f)
    except (OSError, ValueError):
        said = []
    k = f"{sid[:12]}:{way}"
    if k in said:
        return False
    with open(_said_path(), "w", encoding="utf-8") as f:
        json.dump((said + [k])[-400:], f)
    return True


def prompt(ev):
    eff = ev.data.get("effort")
    lvl = str(eff.get("level") or "") if isinstance(eff, dict) else str(eff or "")
    if not lvl or not ev.prompt.strip() or ev.prompt.lstrip().startswith("/"):
        return None
    t0 = sense.clock()
    d = sense.difficulty(ev.prompt)
    way = ("up" if d["tier"] == "hard" and lvl in ("low", "medium") else
           "down" if d["tier"] == "routine" and lvl in ("xhigh", "max") else "")
    sense.log(NAME, way or "fits", sense.since(t0), tier=d["tier"], effort=lvl, sid=ev.sid[:12])
    if not way or not _once(ev.sid, way):
        return None
    if way == "up":
        return {"message": f"deck think: this ask reads hard ({', '.join(d['why'])}) and effort is {lvl}. "
                           f"/effort high gives it room to reason (the next turn re-reads the context once)."}
    return {"message": f"deck think: this ask reads routine ({', '.join(d['why'])}) and effort is {lvl}; "
                       f"a lower effort answers it as well for less."}
