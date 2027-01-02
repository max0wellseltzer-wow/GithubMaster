"""subroute: each subagent call goes to the cheapest model its ask needs, not the session's own big one.

One task makes many calls. Listing files or summarizing a log does not need the frontier model; finding why a test
fails only in one time zone does. Claude Code's Agent tool takes a `model`, and a call without one inherits the
session's. This brace reads the call's prompt (sense.rung: routine -> haiku, standard -> sonnet, hard -> the
session's own model; text mostly in another writing system never below sonnet) and fills in `model` when the call
left it out. A call that names its model is never touched.

Modes (config "lace_subroute": {"mode": ...}):
  shadow  (default) decide and log only: `deck router` shows what it would have saved before it changes anything
  act     fill in the model (Claude Code's updatedInput)
Learned floors: misroute.py records every routed-down call that came back failed. When a tier's misroutes reach
FLOOR_AT of its last WINDOW routed calls, that tier starts one model up. A failed ask asked again in the same session
goes one model above the one that failed.
Skip: "lace_subroute": {"skip": ["Plan", ...]} subagent types it never routes.
"""
import hashlib
import json
import time

from . import path, sense, setting

NAME = "subroute"
ABOUT = "a subagent call with no model goes to the cheapest model its ask needs (shadow: logs only, act: sets it)"
TOOLS = ("Agent", "Task")
WINDOW, FLOOR_AT, MIN_ROWS = 20, 0.30, 5


def _setting(key, default=None):
    return setting(NAME, key, default)


def mode() -> str:
    m = str(_setting("mode", "shadow") or "shadow")
    return m if m in ("shadow", "act") else "shadow"


def key_of(text: str) -> str:
    return hashlib.sha256((text or "").strip().encode("utf-8", "replace")).hexdigest()[:16]


def _calls_path(sid: str) -> str:
    return path("subroute", (sid or "nosid")[:40] + ".json")


def calls(sid: str) -> dict:
    try:
        with open(_calls_path(sid), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _remember(sid: str, k: str, row: dict) -> None:
    d = calls(sid)
    d[k] = row
    if len(d) > 200:
        for old in sorted(d, key=lambda x: d[x].get("t", 0))[:len(d) - 200]:
            d.pop(old, None)
    try:
        with open(_calls_path(sid), "w", encoding="utf-8") as f:
            json.dump(d, f)
    except OSError:
        pass


def floor_for(tier: str, rows: list | None = None) -> str:
    """One model above the tier's usual when its recent routed-down calls fail too often."""
    from . import misroute
    rs = [r for r in (misroute.rows() if rows is None else rows) if r.get("tier") == tier][-WINDOW:]
    if len(rs) < MIN_ROWS:
        return ""
    bad = sum(1 for r in rs if r.get("verdict") == "misroute")
    if bad / len(rs) < FLOOR_AT:
        return ""
    base = {"routine": "haiku", "standard": "sonnet"}.get(tier, "opus")
    return sense.LADDER[min(len(sense.LADDER) - 1, sense.LADDER.index(base) + 1)]


def decide(text: str, sid: str = "", rows: list | None = None) -> dict:
    """{"model", "tier", "script", "why"} for one subagent prompt, after learned floors and same-session retries."""
    from . import misroute
    got = sense.rung(text)
    lifted = floor_for(got["tier"], rows)
    if lifted and sense.LADDER.index(lifted) > sense.LADDER.index(got["model"]):
        got = {**sense.rung(text, lifted), "why": got["why"] + f"; learned floor {lifted} (misroutes in {got['tier']})"}
    failed = misroute.failed_before(sid, text)
    if failed and sense.LADDER.index(failed) >= sense.LADDER.index(got["model"]):
        up = sense.LADDER[min(len(sense.LADDER) - 1, sense.LADDER.index(failed) + 1)]
        got = {**got, "model": up, "why": got["why"] + f"; retry of an ask {failed} failed: {up}"}
    return got


def pre_tool(ev):
    if ev.tool not in TOOLS:
        return None
    t0 = sense.clock()
    text = str(ev.inp.get("prompt") or "")
    if not text or str(ev.inp.get("subagent_type") or "") in (_setting("skip", []) or []):
        return None
    if ev.inp.get("model"):
        sense.log(NAME, "kept", sense.since(t0), model=str(ev.inp["model"]), sid=ev.sid[:12])
        return None
    got = decide(text, ev.sid)
    m = mode()
    acted = m == "act" and got["model"] != "opus"  # opus: the hard ones keep the session's own model
    _remember(ev.sid, key_of(text), {"t": round(time.time(), 1), "model": got["model"] if acted else "inherit",
                                     "would": got["model"], "tier": got["tier"], "acted": acted,
                                     "text": text[:600]})
    sense.log(NAME, got["model"] if got["model"] != "opus" else "inherit", sense.since(t0), mode=m, acted=acted,
              tier=got["tier"], script=got["script"], sid=ev.sid[:12], why=got["why"][:160])
    if not acted:
        return None
    return {"input": {**ev.inp, "model": got["model"]}}
