"""misroute: a subagent that subroute sent to a smaller model and that came back failed is caught, retried one model
up, and counted, so the router learns where its rules are wrong.

A misroute costs more than it saved: the agent notices, tries again, and burns the turns the cheap call was meant to
spare. So every routed-down call is judged by code when it returns:
  failed  an empty or near-empty answer, a hedge ("I couldn't", "unable to", "no access"), or a tool error
  held    anything else
A failed one adds one line for the model (re-run it; Deck sends the same ask one model up) and a `misroute` row to
DECK_HOME/lace/misroutes.jsonl; a held one a `held` row. subroute reads the rows: a retry of a failed ask (same
meaning and subject, sense.same_ask) goes above the model that failed, and a tier whose routed calls fail too often gets a
higher floor. Calls the router did not change (shadow mode, a model named by the caller) are not judged.
"""
import json
import re
import time

from . import path, sense

NAME = "misroute"
ABOUT = "a subagent routed to a smaller model that comes back failed is retried one model up, and the router learns"
SAME = 0.75
SHORT = 40
HEDGE = re.compile(r"\b(i (?:could ?n[o']t|can ?n[o']t|was(?: not|n't) able|am unable|do(?: not|n't) have access)|"
                   r"unable to (?:find|determine|access|complete|read)|no access to|i(?:'m| am) not (?:sure|able)|"
                   r"(?:insufficient|not enough) (?:information|context)|beyond my)\b", re.I)


def _path() -> str:
    return path("misroutes.jsonl")


def rows() -> list:
    return sense.read_jsonl(_path())


def judge(answer: str, error: bool = False) -> tuple:
    """(failed, why), by code."""
    a = (answer or "").strip()
    if error:
        return True, "the call ended in an error"
    if len(a) < SHORT:
        return True, f"answer of {len(a)} chars"
    m = HEDGE.search(a[:1500])
    if m:
        return True, f"hedged: {m.group(0)!r}"
    return False, "answered"


def failed_before(sid: str, text: str) -> str:
    """The model an ask of the same meaning failed on in this session, or ""."""
    if not sid:
        return ""
    best = ""
    for r in rows()[-200:]:
        if r.get("sid") == sid[:12] and r.get("verdict") == "misroute" and sense.same_ask(text, r.get("text", ""), SAME):
            m = r.get("model", "")
            if m in sense.LADDER and (not best or sense.LADDER.index(m) > sense.LADDER.index(best)):
                best = m
    return best


def post_tool(ev):
    if ev.tool not in ("Agent", "Task"):
        return None
    from . import subroute
    text = str(ev.inp.get("prompt") or "")
    rec = subroute.calls(ev.sid).get(subroute.key_of(text))
    if not rec or not rec.get("acted"):
        return None
    t0 = sense.clock()
    resp = ev.resp
    err = isinstance(resp, dict) and bool(resp.get("is_error") or resp.get("error"))
    bad, why = judge(ev.text_out(), err)
    row = {"t": round(time.time(), 1), "sid": ev.sid[:12], "model": rec["model"], "tier": rec.get("tier", ""),
           "verdict": "misroute" if bad else "held", "why": why, "text": text[:600]}
    try:
        with open(_path(), "a", encoding="utf-8", errors="replace") as f:  # half an emoji becomes ?
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass
    sense.log(NAME, row["verdict"], sense.since(t0), model=rec["model"], tier=row["tier"], sid=ev.sid[:12], why=why)
    if not bad:
        return None
    up = sense.LADDER[min(len(sense.LADDER) - 1, sense.LADDER.index(rec["model"]) + 1)]
    return {"context": f"deck misroute: this subagent ran on {rec['model']} (Deck routed it down) and its answer looks "
                       f"failed ({why}). Run the same ask again: Deck sends it to {up}."}
