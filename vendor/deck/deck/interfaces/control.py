"""Control: one action grammar for every screen (window, web, phone, CLI, MCP), for Max and sessions alike.

Every action anyone takes is one **card**: {verb, params, why, by, from}. `act(card)` checks who may do it from
where (capabilities), can preview it, runs it, keeps an undo for 10 minutes, and on a refusal names the one command
that unblocks. The inbox is everything waiting on Max, computed from state; asks are questions a session puts to Max
with options, a default and a deadline. Everything is code: no model, no network unless Max sets push_url.

    deck inbox                     what waits on Max, each with its buttons
    deck do VERB k=v ...           one action card (--preview: what it would touch; --from phone|web|desktop)
    deck words TEXT [--go]         plain words to cards: "hold the cloud session and approve Q4"
    deck ask-max TEXT --option A --option B [--default A] [--minutes 30]    a session asks Max
    deck ask-max status AID | deck asks | deck reply AID CHOICE
    deck now | deck selfcheck | deck undo-card [CID] | deck cards | deck digest | deck unblock TEXT
    deck showmax KIND REF [--why W] | deck seen ID | deck mail [TO TEXT] | deck taskfrom PATH... [--title T]
    deck pasteback [--text T] [--task T] [--go]
"""
import contextlib
import hashlib
import io
import json
import os
import re
import secrets
import subprocess
import time

from deck.base import args as deck_args
from deck.base import core, people, store
from deck.run import runner

CARDS_KEEP = 100
UNDO_MIN = 10
ASK_MAX_MIN = 525600.0  # a year: an ask with minutes=inf ("no deadline") is shown and answered like any other
SHOW_BYTES = 4000

# who may do what, by role. A Claude session is always "agent", whatever surface it names.
PHONE_VERBS = {"approve", "drop", "hold", "wake", "andon", "tell", "give", "reply", "note", "seen", "words", "log",
               "undo", "ack", "reviewed", "queue", "reopen"}
AGENT_VERBS = {"note", "log", "handoff", "step_done", "ask_max", "showmax", "mail", "andon", "words", "queue",
               "task_add"}
MAX_VERBS = PHONE_VERBS | AGENT_VERBS | {"andon_clear", "start", "park", "run", "task_add", "undo"}
QUEUE_VERBS = {"approve": "approved", "drop": "dropped"}  # what each makes of a queued string
CAPS = {"max": MAX_VERBS, "phone": PHONE_VERBS, "agent": AGENT_VERBS}


def role(surface: str = "") -> str:
    if runner.is_agent() or surface in ("agent", "cloud"):
        return "agent"
    return "phone" if surface == "phone" else "max"


def phone_no(s: dict, verb: str, p: dict) -> str:
    """Why this card is refused from a phone, or "". What needs the user's confirm is not confirmed by the phone that
    queued it: whoever holds a lost phone would then run every string that `run` is refused for."""
    if verb not in PHONE_VERBS:
        return f"phone may not {verb} from phone"
    q = next((q for q in s["queue"] if q["id"] == p.get("id")), None) if verb == "approve" else None
    if q and q["by"] == "max (phone)":
        spec = runner.all_strings().get(core.queued(q)[0], {"confirm": True})
        if spec.get("confirm") or spec.get("two_key"):
            return f"{q['id']} was queued from a phone and needs your confirm: not from a phone too"
    return ""


def _c(s: dict) -> dict:
    c = s.setdefault("control", {})
    for k, v in (("cards", []), ("asks", {}), ("shows", {}), ("mail", []), ("seq", 0)):
        c.setdefault(k, v)
    return c


def _id(s: dict, prefix: str) -> str:
    c = _c(s)
    c["seq"] += 1
    return f"{prefix}{c['seq']}"


# ---------------- ops (shared state; replayable like every Deck op) ----------------

@core.op
def control_card(s, verb, params, by, surface, result, ok, undo=None, key="", t=""):
    c = _c(s)
    cid = _id(s, "C")
    c["cards"].append({"id": cid, "t": t, "verb": verb, "params": params, "by": by, "from": surface,
                       "result": str(result)[:300], "ok": bool(ok), **({"undo": undo} if undo else {}),
                       **({"key": key} if key else {})})
    del c["cards"][:-CARDS_KEEP]
    return cid


@core.op
def control_undone(s, cid, who, t=""):
    for x in _c(s)["cards"]:
        if x["id"] == cid:
            x["undone"] = {"t": t, "who": who}
            return f"{cid} undone"
    raise KeyError(f"no card {cid}")


@core.op
def ask_max(s, text, options=None, default="", minutes=30, who="", sid="", tid="", t=""):
    text = " ".join(str(text).split())
    if not text:
        raise ValueError("deck ask-max TEXT: the question")
    options = [str(o) for o in (options or []) if str(o).strip()]
    if default and options and default not in options:
        raise ValueError(f"default {default!r} is not one of the options {options}")
    aid = _id(s, "A")
    _c(s)["asks"][aid] = {"text": text[:400], "options": options, "default": default or (options[0] if options else ""),
                         "named": bool(default), "minutes": min(ASK_MAX_MIN, float(minutes)), "who": who, "sid": sid,
                         "tid": tid, "t": t, "status": "open"}
    core._log(s, t, who or "deck", f"asks the user {aid}: {text[:120]}")
    return aid


def _choice(a: dict, choice: str) -> str:
    choice = str(choice).strip()
    if a["options"]:  # a button's own label first: it can be a number, and then no number is a position
        opts = a["options"]
        place = not any(o.strip().isdigit() for o in opts)
        hit = [o for o in opts if o.strip() == choice][:1] or [o for o in opts if o.strip().lower() == choice.lower()]
        if not hit and choice.isdigit():  # "1" of "3 copies", "1 copy" is the label or the place: asked again
            nth = opts[int(choice) - 1:int(choice)] if place and int(choice) else []
            hit = list(dict.fromkeys(nth + [o for o in opts if re.match(rf"\s*{choice}(?!\d)", o)]))
        elif not hit:
            hit = [o for o in opts if o.lower().startswith(choice.lower())]
        if len(hit) != 1:
            raise ValueError(f"answer one of: {', '.join(opts)}" + (" (or its number)" if place else ""))
        return hit[0]
    if not choice:
        raise ValueError("deck reply AID TEXT: the answer")
    return choice


def _reasoned(a: dict, said: str) -> str:
    """_choice, also with a reason behind the option: "postgres, it scales" is kept whole, so whoever asked never reads a
    bare "yes" where more was said. A condition ("yes, but only after the backup") is no answer yet: asked again."""
    said = str(said)
    try:
        return _choice(a, said)
    except ValueError:
        for m in reversed([*re.finditer(r"\s*(?:[,;:]|[.!](?=\s)|\s[-\u2013\u2014](?=\s))\s*", said)]):
            why = said[m.end():].strip()
            if why and not COND.search(why) and not re.match(r"(but|only|unless|except)\b", why, re.I) and not any(
                    why.lower() == o.strip().lower() for o in a["options"]):
                with contextlib.suppress(ValueError):
                    return _choice(a, said[:m.start()]) + said[m.start():].rstrip()
        raise


def _named(a: dict) -> bool:
    """The session said what it does without an answer. Else the default is only the first option: nobody chose it."""
    return bool(a.get("named", a["default"] and a["default"] not in a["options"][:1]))


def _late(a: dict, now: str) -> bool:
    """Its deadline is past; a reopened ask has its minutes anew."""
    return _min(a.get("again") or a["t"], now) >= a["minutes"]


@core.op
def ask_answer(s, aid, choice, who="max", t=""):
    a = _c(s)["asks"].get(aid)
    if not a:
        raise KeyError(f"no ask {aid} (deck asks)")
    held = a["status"] == "defaulted" and a.get("given", True)  # the session may have gone on with it
    if a["default"] and (held or a["status"] == "open" and _named(a) and not a.get("again") and _late(a, t)):
        raise ValueError(f"{aid} is past its deadline, and the default holds: {a['default']}. The session may have gone on "
                         f"with it; to change that, tell it: deck tell {(a.get('sid') or 'SID')[:8]} TEXT")
    if a["status"] not in ("open", "defaulted"):
        raise ValueError(f"{aid} is already {a['status']}: {a.get('answer', '')}")
    a.update(status="answered", answer=_reasoned(a, choice), by=who, at=t)
    core._log(s, t, who, f"answered {aid}: {a['answer']}")
    return f"{aid} answered: {a['answer']}"


@core.op
def ask_reopen(s, aid, t=""):
    a = _c(s)["asks"].get(aid)
    if not a:
        raise KeyError(f"no ask {aid}")
    for k in ("answer", "by", "at", "read", "given"):  # read: the session is told the next answer too
        a.pop(k, None)
    a.update(status="open", again=t)
    return f"{aid} open again"


@core.op
def ask_read(s, aid, t=""):
    a = _c(s)["asks"].get(aid)
    if a:
        a["read"] = t
    return "read"


@core.op
def ask_default(s, aid, given=True, t=""):
    """given: the session named it or has read it; else only the user has."""
    a = _c(s)["asks"].get(aid)
    if a and a["status"] == "defaulted" and given:
        a.pop("given", None)
    if a and a["status"] == "open":
        a.update(status="defaulted", answer=a["default"], at=t, **({} if given else {"given": False}))
        core._log(s, t, "deck", f"{aid} timed out: went on with the default {a['default']!r}")
    return f"{aid} {a['status'] if a else 'missing'}"


@core.op
def show_add(s, kind, ref, why="", who="", body="", t=""):
    sid = _id(s, "S")
    _c(s)["shows"][sid] = {"kind": kind, "ref": ref, "why": why, "who": who, "body": str(body)[:SHOW_BYTES],
                           "t": t, "seen": ""}
    return sid


@core.op
def show_seen(s, sid, seen=True, t=""):
    x = _c(s)["shows"].get(sid)
    if not x:
        raise KeyError(f"no show {sid} (deck inbox)")
    x["seen"] = t if seen else ""
    return f"{sid} {'seen' if seen else 'back in the inbox'}"


@core.op
def mail_send(s, to, text, frm, t=""):
    mid = _id(s, "M")
    _c(s)["mail"].append({"id": mid, "to": to, "text": " ".join(str(text).split())[:600], "from": frm, "t": t,
                          "read": []})
    del _c(s)["mail"][:-200]
    return mid


@core.op
def mail_read(s, sid, ids, t=""):
    for m in _c(s)["mail"]:
        if m["id"] in ids and sid not in m["read"]:
            m["read"].append(sid)
    return f"{len(ids)} read"


@core.op
def fail_ack(s, name, run, t=""):
    _c(s).setdefault("acked", {})[name] = run
    return f"{name} failure seen"


@core.op
def task_reviewed(s, tid, yes=True, who="max", t=""):
    tid = core._task(s, tid)["id"]
    rv = _c(s).setdefault("reviewed", {})
    if yes:
        rv[tid] = {"t": t, "who": who}
    else:
        rv.pop(tid, None)
    return f"{tid} {'reviewed' if yes else 'back in the inbox'}"


@core.op
def step_undo(s, tid, n, was="", t=""):
    """was: what the undone card did to a step that two must tick: "done", or the name it claimed the step for. The
    other one's tick stays."""
    task = core._task(s, tid)
    st = task["steps"][int(n) - 1]
    if was and was != "done" and (st["done"] or (st.get("claimed") or {}).get("who") != was):
        raise ValueError(f"{task['id']} step {n} was ticked again since, so its first tick was not undone")
    st["done"] = False
    st.pop("at", None)
    if was != "done":
        st.pop("claimed", None)
    return f"{task['id']} step {n} open again"


@core.op
def put_back(s, sessions, at, start="", stop="", focus="", task="", t=""):
    """Undo of a start, park, hold or wake (_move): what the card changed is again as it was. A session someone has held,
    woken or moved since stays as it is; a task that has gone on since is said, and nothing is done."""
    mine = [k for k, (_, left) in sessions.items() if [s["sessions"].get(k, {}).get(x) for x in ("status", "reason", "since")] == [*left, at]]
    out = []
    if stop:
        x = core._task(s, stop)
        if x["status"] != "active":
            raise ValueError(f"{x['id']} is {x['status']} by now, so its start was not undone")
        out.append(core._park(s, x, t, f"the start of {x['id']} was undone"))
        if x.get("started") == at:
            x.pop("started")
        if x.get("spike") and (x.get("timebox") or {}).get("from") == at:
            x.pop("timebox")
        if focus in s["projects"] and s["focus"] == x["project"]:
            s["focus"] = focus
    if start:
        x = core._task(s, start)
        a = core.active(s, x["project"])
        if not stop and (a or x["status"] != "todo"):
            raise ValueError(f"{(a or x)['id']} is {(a or x)['status']} by now, so {x['id']} was not started again")
        if x["status"] == "todo":
            x["status"] = "active"
            out.append(f"{x['id']} active again")
    for k in mine:
        se = s["sessions"][k]
        was = sessions[k][0]
        if task:
            se["task"] = task
        if was["status"] == "held" and str(was["reason"]).startswith("andon:"):  # at work, but for a stop that may be over
            was = {**was, "status": "working", "reason": ""}
            se["status"] = "held"
        if was["status"] != "working" or not core._line_stopped(s, k, se, t):
            se.update(was)
        out.append(f"{k[:8]} {se['status']}" + (f" ({se['reason']})" if se.get("reason") else ""))
    return "; ".join(out) or "nothing was left to put back"


# ---------------- reading ----------------

def _min(a: str, b: str) -> float:
    return core.minutes_since(a, b) if a and b else 0.0


def ask_status(s: dict, aid: str, write: bool = True) -> dict:
    """The ask, with a passed deadline turned into its default (written once, and once more when who asked looks after
    the user did: from then on the session may go on with it)."""
    a = _c(s)["asks"].get(aid)
    if not a:
        raise KeyError(f"no ask {aid} (deck asks)")
    late = a["status"] == "open" and _late(a, store.now())
    given = _named(a) or runner.is_agent() or a.get("sid", "") == deck_args.sid()
    if write and (late or given and a["status"] == "defaulted" and not a.get("given", True)) and \
            not people.may_change(s, "ask_default"):
        core.change("ask_default", aid=aid, given=given)
        return ask_status(core.state(), aid, write=False)
    if late:
        a = {**a, "status": "defaulted", "answer": a["default"]}
    return {"id": aid, **a}


def _mine(s: dict, sid: str) -> set:
    se = s["sessions"].get(sid, {})
    return {x for x in (sid, sid[:8], se.get("label", "")) if x}


def _mail_to(s: dict, to: str, sid: str = "") -> set:
    """The sessions mail to a label or an id is for. The first signs of an id will do; those of a label are another name.
    "claude LABEL", as a mail and a handoff show their sender, is that session."""
    return {k for k, v in s["sessions"].items() if to and to == v.get("label")} or \
        {k for k in (sid, *s["sessions"]) if to and (to == k or len(to) >= 4 and k.startswith(to))} or \
        (_mail_to(s, to[7:], sid) if to.startswith("claude ") else set())


def _from(s: dict, who: str) -> str:
    """The sender a mail shows: a session's label alone, but "claude LABEL" when that would read as the user's own mail."""
    bare = who.removeprefix("claude ")
    names = "|".join(re.escape(x) for x in {"max", "user", people.me(), *(s.get("people") or {})})
    return who if re.match(rf"\W*(?:the\s+)?(?:{names})\b", bare, re.I) else bare


def mail_for(s: dict, sid: str, unread: bool = True) -> list:
    me = _mine(s, sid)
    sent = {_from(s, f"claude {x}") for x in me}
    return [m for m in _c(s)["mail"] if (m["to"] == "all" or sid in _mail_to(s, m["to"], sid))
            and m["from"] not in sent and not (unread and sid in m["read"])]


def mail_max(s: dict) -> list:
    """The mail nobody at this terminal has read yet: to the user, by any name a session has for them, or to all."""
    me = people.me()
    return [m for m in _c(s)["mail"] if people.same(str(m["to"])) in ("max", "user", me, "all") and me not in m["read"]]


def _unfilled(q: dict) -> str:
    """What the user should know before a yes: names in the string's steps that its arguments give no value."""
    got = runner.blanks(*core.queued(q))
    return f"; no value for {', '.join(got)}: it runs as written" if got else ""


def needs_you(s: dict) -> list:
    """Everything waiting on Max, most urgent first. Each item carries its buttons as action cards."""
    out, now, c = [], store.now(), _c(s)
    if s.get("andon"):
        a = s["andon"]
        out.append({"id": "andon", "kind": "andon", "urgent": True, "t": a["t"],
                    "text": f"ANDON by {a['who']}: {a['text']} ({len(a.get('held', []))} held)",
                    "actions": [{"label": "Clear", "verb": "andon_clear", "params": {}}]})
    for aid, a in c["asks"].items():
        if a["status"] != "open" and a.get("given", True):
            continue
        was = a.get("again") or a["t"]
        left = max(0, min(ASK_MAX_MIN, a["minutes"]) - _min(was, now))  # inf or nan: asked by an older Deck
        acts = [{"label": o, "verb": "reply", "params": {"id": aid, "choice": o}} for o in a["options"]]
        out.append({"id": aid, "kind": "ask", "urgent": left <= 15, "t": a["t"],
                    "text": f"{a['who'] or 'a session'} asks: {a['text']} (default {a['default'] or '-'} " + (
                        "holds: its deadline passed)" if left <= 0 and _named(a) and was == a["t"] else
                        f"in {int(left)} min)"),
                    "actions": acts or
                    [{"label": "Answer", "verb": "reply", "params": {"id": aid, "choice": ""}}]})
    for q in s["queue"]:
        if q["status"] == "waiting":
            out.append({"id": q["id"], "kind": "queue", "urgent": q.get("sev", 2) == 1, "t": q.get("t", ""),
                        "text": f"run {q['string']}? queued by {q['by']} ({q['where']})" + _unfilled(q),
                        "actions": [{"label": "Approve", "verb": "approve", "params": {"id": q["id"]}},
                                    {"label": "Drop", "verb": "drop", "params": {"id": q["id"]}}]})
    for sid, se in s["sessions"].items():
        if se.get("status") == "held" and not str(se.get("reason", "")).startswith("andon:"):
            label = se.get("label") or sid[:8]
            ap = (se.get("appeal") or {}).get("text", "")
            out.append({"id": f"hold:{sid[:8]}", "kind": "hold", "urgent": False, "t": se.get("since", ""),
                        "text": f"{label} held: {se.get('reason', '')}" + (f"; appeals: {ap}" if ap else ""),
                        "actions": [{"label": "Wake", "verb": "wake", "params": {"id": sid}}]})
    for t in s["tasks"]:
        for i, st in enumerate(t["steps"], 1):
            if st.get("verify") and st.get("claimed") and not st["done"]:
                out.append({"id": f"verify:{t['id']}:{i}", "kind": "verify", "urgent": False,
                            "t": st["claimed"].get("t", ""),
                            "text": f"{t['id']} step {i} needs a second tick: {st['text']} (claimed by "
                                    f"{st['claimed']['who']})",
                            "actions": [{"label": "Tick", "verb": "step_done", "params": {"task": t["id"], "n": i}}]})
    for xid, x in c["shows"].items():
        if not x["seen"]:
            out.append({"id": xid, "kind": "show", "urgent": False, "t": x["t"],
                        "text": f"{x['who'] or 'a session'} shows you {x['kind']} {x['ref']}: {x['why']}",
                        "body": x["body"], "actions": [{"label": "Seen", "verb": "seen", "params": {"id": xid}}]})
    for m in mail_max(s):  # a line to all is for the sessions; one to the user waits on them
        if m["to"] != "all":
            out.append({"id": m["id"], "kind": "mail", "urgent": False, "t": m["t"],
                        "text": f"mail from {m['from']}: {m['text']}",
                        "actions": [{"label": "Seen", "verb": "seen", "params": {"id": m["id"]}}]})
    acked = c.get("acked", {})
    latest = {}
    for r in s["runs"]:
        latest[r["string"]] = r
    for name, r in latest.items():  # jidoka (#5): a string whose newest run failed waits for Max
        if not r["ok"] and acked.get(name) != r.get("id") and not any(
                core.queued(q)[0] == name and q["status"] in ("waiting", "approved", "running") for q in s["queue"]):
            bad = next((x for x in r.get("steps", []) if x.get("code")), {})
            out.append({"id": f"fail:{name}", "kind": "failed", "urgent": False, "t": str(r.get("id", ""))[:15],
                        "text": f"string {name} FAILED ({r.get('by', '')}, {r.get('secs', '?')}s)"
                                + (f" at: {bad.get('step', '')[:80]}" if bad else ""), "body": r.get("log", ""),
                        "actions": [{"label": "Run again", "verb": "queue", "params": string_card(name, r.get("args") or {})},
                                    {"label": "Seen", "verb": "ack", "params": {"name": name, "run": r.get("id", "")}}]})
    rv, week = c.get("reviewed", {}), _week_ago()
    for t in s["tasks"]:  # expediter (#122): finished work nobody has looked at yet
        if t["status"] == "done" and t["id"] not in rv and str(t.get("finished", "")) >= week:
            ho = (t.get("handoff") or {}).get("text", "")
            out.append({"id": f"review:{t['id']}", "kind": "review", "urgent": False, "t": t.get("finished", ""),
                        "text": f"{t['id']} done, not reviewed: {t['title']}", "body": ho,
                        "actions": [{"label": "Reviewed", "verb": "reviewed", "params": {"task": t["id"]}},
                                    {"label": "Reopen", "verb": "reopen", "params": {"task": t["id"], "why": "not right on review"}}]})
    out.sort(key=lambda i: (not i["urgent"], i["t"] or ""))
    return out


def _week_ago() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(max(0.0, time.time() - 7 * 86400)))


def inbox_text(items: list) -> str:
    if not items:
        return "nothing waits on you"
    lines = [f"{len(items)} wait on you:"]
    for it in items:
        btn = "  ".join(f"[{a['label']}: deck do {a['verb']} " + " ".join(f"{k}={v}" for k, v in a["params"].items())
                        + "]" for a in it["actions"])
        lines.append(f"{'!' if it['urgent'] else ' '} {it['id']:<14} {it['text']}\n      {btn}")
    return "\n".join(lines)


def glance(s: dict) -> dict:
    """The one-line view: what a phone widget, the tray light and a status line show."""
    a = core.active(s)
    nxt = core.next_step(a)
    slot = {}
    try:
        from deck.sessions import live
        slot = (live.call("state", wait_ms=300).get("state") or {}).get("slot") or {}
    except Exception:  # noqa: BLE001 expected: the link may be down; a glance never fails for it
        pass
    holder = slot.get("sid", "")
    label = s["sessions"].get(holder, {}).get("label") or holder[:8]
    return {"rev": s["rev"], "andon": bool(s.get("andon")), "task": a["id"] if a else "",
            "title": a["title"] if a else "", "step": f"{nxt[0]}/{len(a['steps'])}" if a and nxt else
            (f"{len(a['steps'])}/{len(a['steps'])}" if a else ""), "slot": label or "free",
            "needs_you": len(needs_you(s))}


def glance_text(g: dict) -> str:
    return ("ANDON  " if g["andon"] else "") + (f"{g['task']} {g['step']} {g['title'][:40]}" if g["task"] else
                                                 "no active task") + f" | slot: {g['slot']} | {g['needs_you']} for you"


# ---------------- refusals that name their unblock ----------------

UNBLOCK = (
    (r"^refused: that would replace the handoff", "deck brief shows it whole; go on from there"),
    (r"is a viewer on this Deck", "an owner runs: deck people add NAME member"),
    (r"an owner's switch", "an owner does it, or gives you another role: deck people"),
    (r"queued from a phone", "approve it on the PC: deck approve ID, or the Deck window"),
    (r"does not exist yet \(poka-yoke\)", "make that file, then tick the step again"),
    (r"no active task", "deck ready (what can start), then the user: deck start ID"),
    (r"second pair of eyes|claimed it", "another session or the user ticks the step: deck step-done ID N"),
    (r"is not the active task|held", "deck appeal TEXT (the user sees it in deck inbox) or wait for deck wake"),
    (r"slot", "deck wait (queue for the edit slot); reads and planning go on meanwhile"),
    (r"The user's switch|the user only|only the user|may not|not allowed", "deck ask-max QUESTION --option A --option B (the user answers anywhere)"),
    (r"live link", "open the Deck window, or run: deck live"),
    (r"no string", "deck strings lists them"),
    (r"circuit", "deck flaky shows why; the user resets with deck circuit"),
    (r"no task T|no task", "deck tasks --all lists task ids"),
    (r"no Q\d|queue", "deck queue lists queue ids"),
    (r"no ask", "deck asks lists them"),
    (r"no show|no card", "deck inbox / deck cards list ids"),
    (r"andon|line is stopped", "The user clears it: deck andon clear (deck inbox shows why)"),
)


def unblock(msg: str) -> str:
    for pat, fix in UNBLOCK:
        if re.search(pat, str(msg), re.I):
            return fix
    return "deck doctor (every check, each with its fix)"


# ---------------- verbs ----------------

def _who_now(surface: str) -> str:
    if role(surface) == "agent":
        return (getattr(deck_args.FOR, "plan", None) or {}).get("who") or deck_args.who()
    return "max" + (f" ({surface})" if surface not in ("", "cli") else "")


def _sess(s: dict, ref: str) -> str:
    ref = str(ref)
    if ref in s["sessions"]:
        return ref
    hits = [k for k, v in s["sessions"].items() if k.startswith(ref) or (v.get("label") or "").lower() == ref.lower()]
    if not hits and ref.startswith("claude "):  # as its mail and its handoffs name it
        return _sess(s, ref[7:])
    if len(hits) != 1:
        raise KeyError(f"no single session {ref!r} (deck sessions)")
    return hits[0]


def _live(name: str, **a) -> str:
    from deck.sessions import live
    out = live.call(name, wait_ms=3000, **a)
    if int(out.get("code", 0) or 0) not in (0,):
        raise RuntimeError(out.get("text", f"{name} refused"))
    return out.get("text", "ok")


def _cli(argv: list) -> str:
    from deck.base import cli
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli.main(argv)
    if code not in (0, 3):
        raise RuntimeError(buf.getvalue().strip() or f"deck {' '.join(argv)} failed")
    return buf.getvalue().strip()


def _task_id(s: dict, p: dict) -> str:
    tid = p.get("task") or ""
    if not tid:
        t = core.session_task(s, deck_args.sid())
        if not t:
            raise ValueError("no active task; give task=ID")
        tid = t["id"]
    return core._task(s, tid)["id"]


def _unread(s: dict, p: dict, surface: str) -> str:
    """Why a session's handoff card may not replace the handoff that is there, or '' (the check of deck handoff)."""
    if role(surface) != "agent":
        return ""
    from deck.commands import handoff
    return handoff._guard(s, _task_id(s, p), "", str(p.get("text", "")), False)


def _move(verb: str, p: dict, who: str, s: dict):
    """hold, wake, start, park: each changes more than it names (a start parks a task and holds its sessions), or less (a
    hold of a held session). So the undo is what was there before, `back`; op and args are the nearest an older Deck has."""
    at, back = store.now(), {}
    if verb in ("hold", "wake"):
        sid = _sess(s, p["id"])
        se = s["sessions"][sid]
        op, args = ("session_hold", {"sid": sid, "reason": p.get("reason") or f"held by {who}"}) if verb == "hold" else \
            ("session_wake", {"sid": sid})
        old = {"op": "session_wake", "args": {"sid": sid}} if verb == "hold" and se.get("status") == "working" else \
            {"op": "session_hold", "args": {"sid": sid, "reason": se.get("reason") or "held"}}
        if verb == "wake" and se.get("task"):
            back["task"] = se["task"]
    else:
        x = core._task(s, p["task"])
        on, a = x["status"] == "active", core.active(s, x["project"])
        op, args = f"task_{verb}", {"tid": x["id"]}
        if verb == "start" and not on:
            back.update(stop=x["id"], **({"start": a["id"]} if a else {}), **({"focus": s["focus"]} if s["focus"] else {}))
        elif verb == "park" and on:
            back["start"] = x["id"]
        old = {"op": "task_start", "args": {"tid": back["start"]}} if "start" in back else {"op": "task_park", "args": args}
    out = core.change(op, **args, t=at)
    now, keep = core.state()["sessions"], ("status", "reason", "since", "drift", "appeal", "archived")
    back["sessions"] = {k: [{x: v[x] for x in keep if x in v}, [now[k]["status"], now[k]["reason"]]] for k, v in s["sessions"].items()
                        if k in now and now[k].get("since") == at and any(now[k].get(x) != v.get(x) for x in ("status", "reason"))}
    return out, {**old, "back": {**back, "at": at}} if back["sessions"] or "start" in back or "stop" in back else None


def _do(verb: str, p: dict, who: str, surface: str):
    """Run one verb. Returns (text, undo spec or None)."""
    s = core.state()
    c = core.change
    why = role(surface) == "phone" and phone_no(s, verb, p)
    if why:
        raise ValueError(why)
    if verb in ("approve", "drop"):
        return c("queue_set", qid=p["id"], status=QUEUE_VERBS[verb]), \
            {"op": "queue_set", "args": {"qid": p["id"], "status": "waiting"}}
    if verb in ("hold", "wake", "start", "park"):
        return _move(verb, p, who, s)
    if verb == "andon":
        out = c("andon_pull", who=who, text=p.get("text") or "stopped from " + surface, by=deck_args.actor())
        return out, {"op": "andon_clear", "args": {"who": who, "note": "undone"},  # the stop beside it: an older Deck's op has none
                     "stop": (core.state().get("andon") or {}).get("t", "")}
    if verb == "andon_clear":
        return c("andon_clear", who="max", note=p.get("note", "")), None
    if verb == "tell":
        return _live("tell", to=_sess(s, p["id"]) if p.get("id") not in ("slot", "") else _slot_holder(),
                     text=p["text"]), None
    if verb == "give":
        return _live("give", to=_sess(s, p["id"])), None
    if verb == "reply":
        a = _c(s)["asks"].get(p["id"])
        if a and _named(a) and not a.get("again"):
            ask_status(s, p["id"])  # past its deadline it is settled now, and leaves the inbox
        out = c("ask_answer", aid=p["id"], choice=p.get("choice", ""), who=who)
        a = _c(core.state())["asks"][p["id"]]
        if a.get("sid"):
            with contextlib.suppress(Exception):
                _live("tell", to=a["sid"], text=f"The user answered {p['id']} ({a['text'][:80]}): {a['answer']}")
        return out, {"op": "ask_reopen", "args": {"aid": p["id"]}}
    if verb == "note":
        if p["key"].startswith("decision-") and role(surface) == "agent":  # as deck note refuses it
            raise ValueError("a decision is not reopened by a session; only the user changes one")
        old = s["notes"].get(p["key"])
        out = c("note_set", key=p["key"], text=p["text"], who=who)
        return out, ({"op": "note_set", "args": {"key": p["key"], "text": old["text"], "who": who}} if old else
                     {"op": "note_del", "args": {"key": p["key"]}})
    if verb == "log":
        return c("log_add", who=who, text=p["text"]), None
    if verb == "handoff":
        no = _unread(s, p, surface)
        if no:
            raise ValueError(no)
        return c("handoff", tid=_task_id(s, p), who=who, text=p["text"]), None
    if verb == "step_done":
        tid = _task_id(s, p)
        had = core.step_at(core._task(s, tid), p["n"]).get("done")  # a card that changed nothing has nothing to undo
        return core.tick(tid, int(p["n"]), who), None if had else {"op": "step_undo", "args": {"tid": tid, "n": int(p["n"])}}
    if verb == "task_add":
        return c("task_add", title=p["title"], paths=_list(p.get("paths"), None)), None
    if verb in ("run", "queue"):
        if verb == "run" and role(surface) == "max" and surface != "phone":
            return _cli(["run", p["name"]] + [f"{k}={v}" for k, v in string_args(p).items()]), None
        args, agent = string_args(p), role(surface) == "agent"
        why = runner.args_no(args, agent=agent, spec=runner.all_strings().get(p["name"]))
        if why:
            raise ValueError(why)
        return runner.enqueue(p["name"], args, who, "desktop", agent), None
    if verb == "reopen":
        return c("task_reopen", tid=p["task"], why=p.get("why") or "reopened", who=who), None
    if verb == "ack":
        return c("fail_ack", name=p["name"], run=p.get("run", "")), None
    if verb == "reviewed":
        had = core._task(s, p["task"])["id"] in _c(s).get("reviewed", {})
        return c("task_reviewed", tid=p["task"], who=who), None if had else {"op": "task_reviewed", "args": {"tid": p["task"], "yes": False}}
    if verb == "seen":
        if any(m["id"] == p["id"] for m in _c(s)["mail"]):
            return c("mail_read", sid=people.me(), ids=[p["id"]]), None
        had = _c(s)["shows"].get(p["id"], {}).get("seen")
        return c("show_seen", sid=p["id"]), None if had else {"op": "show_seen", "args": {"sid": p["id"], "seen": False}}
    if verb == "ask_max":
        aid = c("ask_max", text=p["text"], options=_list(p.get("options")), default=p.get("default", ""),
                minutes=float(p.get("minutes", 30)), who=who, sid=deck_args.sid(), tid=p.get("task", ""))
        notify(f"{who} asks: {p['text']}", urgent=float(p.get("minutes", 30)) <= 15)
        return f"{aid}: asked the user (deck ask-max status {aid}; past the deadline the default holds)", None
    if verb == "showmax":
        xid = c("show_add", kind=p.get("kind", "text"), ref=p.get("ref", ""), why=p.get("why", ""), who=who,
                body=p.get("body", ""))
        notify(f"{who} shows you {p.get('kind', 'text')} {p.get('ref', '')}", urgent=False)
        return f"{xid}: pinned in the user's inbox", {"op": "show_seen", "args": {"sid": xid}}
    if verb == "mail":
        mid = c("mail_send", to=p["to"], text=p["text"], frm=_from(s, who))
        with contextlib.suppress(Exception):  # a live nudge when the link is up; the mail waits either way
            if p["to"] not in ("all", "max"):
                _live("tell", to=_sess(core.state(), p["to"]), text=f"mail from {who}: {p['text'][:200]}")
        there = people.same(p["to"]) in ("all", "max", "user", people.me()) or _mail_to(core.state(), p["to"]) or \
            people.listed(s.get("people") or {}, p["to"]) in (s.get("people") or {})  # it waits in that person's inbox
        return f"{mid} sent to {p['to']}" + ("" if there else "; no session is called that now, so it waits for one "
                                             "(deck sessions)"), None
    if verb == "words":
        return run_words(p["text"], surface=surface, go=True), None
    if verb == "undo":
        return undo_card(p["id"], surface=surface), None
    raise ValueError(f"no verb {verb}; verbs: {', '.join(sorted(MAX_VERBS))}")


def string_card(name: str, args: dict) -> dict:
    """The params of a card that runs a string: its arguments beside its name. One called `name` goes as args.name."""
    return {**{"args.name" if k == "name" else k: v for k, v in args.items()}, "name": name}


def string_args(p: dict) -> dict:
    return {k.removeprefix("args."): v for k, v in p.items() if k != "name"}


def flat(x) -> str:
    """A param as the one text a command line or a card carries; a list goes as JSON, and _list reads it back."""
    return json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else str(x)


def _list(x, sep: str | None = "|") -> list:
    if str(x).lstrip().startswith("[") and not isinstance(x, list):
        with contextlib.suppress(ValueError):  # not JSON: an option or a glob that begins with [
            x = [flat(o) for o in json.loads(x)]
    if isinstance(x, list):
        return x
    return [o.strip() for o in str(x or "").split(sep) if o.strip()]


def _slot_holder() -> str:
    from deck.sessions import live
    sid = ((live.call("state", wait_ms=1000).get("state") or {}).get("slot") or {}).get("sid", "")
    if not sid:
        raise RuntimeError("the slot is free: nobody to tell")
    return sid


def not_yours(verb: str) -> str:
    """'' or why the role of the person here (deck people) stops this card, a session's too. A plan fires with the rights
    of whoever made it, on whichever machine sees it first: whether it may clear the andon was asked when it was armed."""
    s = core.state()
    why = people.may_change(s, verb)
    if not why and verb == "andon_clear" and not getattr(deck_args.FOR, "plan", None) and not people.is_owner(s):
        why = f"clearing the andon is an owner's switch ({people.me()} is a {people.role(s)}; deck people)"
    return why


def _whose(s: dict, undo: dict, surface: str) -> dict:
    """Which stop an undo may lift. An owner's: the one its card pulled. Anyone else may not clear a stop, but take back
    their own for the 10 minutes that it is new (pulling the cord again starts no others)."""
    stop = undo.get("stop")
    if role(surface) != "agent" and people.is_owner(s):
        return {"stop": stop}
    return {"stop": stop, "by": deck_args.actor() if _min(stop, store.now()) <= UNDO_MIN else ""}


def lift_no(s: dict, undo: dict, surface: str) -> str:
    """Why this undo of a stop is refused here, or ""."""
    why = core.stays_stopped(s, **_whose(s, undo, surface))
    return why and (not_yours("andon_clear") or why)


def preview(verb: str, p: dict, surface: str = "") -> str:
    """What a card would touch, without doing it."""
    s = core.state()
    r = role(surface)
    why = (phone_no(s, verb, p) if r == "phone" else "" if verb in CAPS[r] else f"{r} may not {verb}") or not_yours(verb)
    head = f"{verb} as {r}" + (f" (REFUSED: {why})" if why else "")
    try:
        if verb in ("approve", "drop"):
            q = next((q for q in s["queue"] if q["id"] == p.get("id")), None)
            if not q:
                return f"{head}: no {p.get('id')} (deck queue)"
            spec = runner.all_strings().get(core.queued(q)[0], {})
            steps = spec.get("steps", []) if isinstance(spec, dict) else []
            what = f"string {q['string']} ({len(steps)} steps" + (f": {steps[0]}" if steps else "") + ")"
            return f"{head}: {what}, queued by {q['by']}{_unfilled(q)}" + ("" if q["status"] == "waiting" else f", {q['status']} now")
        if verb in ("hold", "wake", "tell", "give"):
            sid = _sess(s, p["id"]) if p.get("id") not in (None, "", "slot") else "slot holder"
            se = s["sessions"].get(sid, {})
            return f"{head}: session {se.get('label') or sid[:8]} on {se.get('task') or '-'} now {se.get('status', '?')}"
        if verb == "andon":
            n = sum(v.get("status") == "working" for v in s["sessions"].values())
            return f"{head}: holds {n} working session(s) until the user clears"
        if verb in ("step_done", "handoff", "start", "park"):
            t = core._task(s, _task_id(s, p))
            lacks = core.step_lacks(s, t["id"], p["n"]) if verb == "step_done" else _unread(s, p, surface) if verb == "handoff" else ""
            return f"{head}: task {t['id']} {t['title']} ({t['status']})" + (
                f", step {p['n']}: {t['steps'][int(p['n']) - 1]['text']}" if verb == "step_done" else "") + (
                f" (REFUSED: {lacks})" if lacks else "")
        if verb == "note":
            old = s["notes"].get(p.get("key", ""))
            return f"{head}: note {p.get('key')} " + (f"replaces: {old['text'][:80]}" if old else "is new")
        if verb == "words":
            return head + ": " + run_words(p.get("text", ""), surface)
    except (KeyError, StopIteration, IndexError, ValueError) as e:
        return f"{head}: {e}"
    return f"{head}: " + ", ".join(f"{k}={v}" for k, v in p.items())


def act(verb: str, params: dict | None = None, surface: str = "cli", do_preview: bool = False,
        why: str = "", key: str = "") -> dict:
    """The one door every screen and every tool goes through. key: a card sent twice (a phone retrying) runs once."""
    params, key = dict(params or {}), key.encode("utf-8", "replace").decode()[:80]  # as the card keeps it
    one = f"card-{hashlib.sha1(key.encode()).hexdigest()[:12]}.lock"
    with core.command(params.values()):
        if not key or do_preview:
            return _act(verb, params, surface, do_preview, why, key)
        try:
            with store.lock(one):  # the retry can come while the first is still at work, in another thread or process
                return _act(verb, params, surface, do_preview, why, key)
        except TimeoutError as e:
            if one not in str(e):
                raise
            return {"ok": False, "text": f"this {verb} card is still being applied; it is not run again",
                    "unblock": "deck cards shows how it ended"}


def _act(verb: str, params: dict, surface: str, do_preview: bool, why: str, key: str) -> dict:
    r = role(surface)
    if do_preview:
        return {"ok": True, "text": preview(verb, params, surface)}
    if key:
        old = next((x for x in _c(core.state())["cards"] if x.get("key") == key), None)
        if old:
            return {"ok": old["ok"], "text": f"already applied as {old['id']}: {old['result']}", "cid": old["id"],
                    "repeat": True}
    if verb not in CAPS[r]:
        msg = f"{r} may not {verb} from {surface or 'here'}"
        return {"ok": False, "text": msg, "unblock": unblock("The user only" if r != "max" else msg)}
    why_not = not_yours(verb)  # before anything runs: not every card's work is a change to the state, which asks this too
    if why_not:
        return {"ok": False, "text": why_not, "unblock": unblock(why_not)}
    who = _who_now(surface)
    from deck.work import autopilot
    if r in ("max", "phone") and not getattr(deck_args.FOR, "plan", None):  # a plan that fires by itself says nothing of where the user is
        seen(surface if surface != "cli" else "desktop")
    try:
        text, undo = _do(verb, params, who, surface)
        ok = True
    except (KeyError, ValueError, IndexError, RuntimeError, OSError, TimeoutError) as e:
        text, undo, ok = str(e).strip("'\""), None, False
    outer = verb in ("undo", "words")  # their own cards are written by what they run; here only the key is kept
    if outer and not key:
        return {"ok": ok, "text": str(text)}
    cid = ""
    with contextlib.suppress(PermissionError):  # a viewer's Deck changes nothing, so it keeps no card either
        cid = core.change("control_card", verb=verb, params={k: str(v)[:200] for k, v in params.items()}, by=who,
                          surface=surface, result=text, ok=ok, undo=undo if ok else None, key=key[:80])
    if outer:
        return {"ok": ok, "text": str(text)}
    offer = ok and undo and not (undo["op"] == "andon_clear" and lift_no(core.state(), undo, surface))
    out = {"ok": ok, "text": str(text), "cid": cid, "undo": bool(offer)}
    if ok:
        with contextlib.suppress(Exception):  # if-then plans that this action makes true fire now
            autopilot.tick()
    if not ok:
        out["unblock"] = unblock(text)
    if why:
        out["why"] = why
    return out


def act_text(r: dict) -> str:
    return r["text"] + (f"\n  unblock: {r['unblock']}" if r.get("unblock") else "") + \
        (f"\n  ({r['cid']}; undo for {UNDO_MIN} min: deck undo-card {r['cid']})" if r.get("undo") else "")


def undo_no(card: dict) -> str:
    """Why this card cannot be undone, or ""."""
    if card.get("undone"):
        return f"{card['id']} was already undone"
    if not card.get("undo"):
        return f"{card['id']} ({card['verb']}) has no undo"
    if _min(card["t"], store.now()) > UNDO_MIN:
        return f"{card['id']} is older than {UNDO_MIN} min; undo by hand"
    return ""


def undo_card(cid: str, surface: str = "cli") -> str:
    s = core.state()
    moved = store.mistaken("control_undone", {"cid": cid})
    if moved:
        raise ValueError(moved)
    card = next((x for x in _c(s)["cards"] if x["id"] == cid), None)
    if not card:
        raise KeyError(f"no card {cid} (deck cards)")
    why = undo_no(card)
    if why:
        raise ValueError(why)
    if role(surface) == "agent" and not card["by"].startswith("claude"):
        raise ValueError(f"{cid} was the user's: a session may not undo it (the user only)")
    u = card["undo"]
    no = lift_no(s, u, surface) if u["op"] == "andon_clear" else ""
    if no:
        raise ValueError(no)
    # only what the card itself did is undone (not a run since); asked here, as an older Deck's undo reads the card too
    was = {"was": QUEUE_VERBS[card["verb"]]} if u["op"] == "queue_set" else \
        {"was": [card["params"]["text"], card["t"]]} if card["verb"] == "note" else \
        {"was": card["by"] if " claimed by " in card["result"] else "done"} if u["op"] == "step_undo" else \
        _whose(s, u, surface) if u["op"] == "andon_clear" else {}
    out = core.change("put_back", **u["back"]) if u.get("back") else core.change(u["op"], **u["args"], **was)
    core.change("control_undone", cid=cid, who=_who_now(surface))
    return f"{cid} undone: {out}"


# ---------------- plain words (no model: a small grammar) ----------------

VERB_WORDS = (
    ("andon_clear", r"(clear|lift|end)( the)? (andon|stop)|start (the )?line|resume everything|"
                    r"andon (clear(ed)?|(is )?(off|over|done|lifted)(?=[\s.!]*$))"),  # Deck itself prints: deck andon clear
    ("andon", r"stop (everything|all|the line)|andon|emergency stop|halt all"),
    ("approve", r"approve|allow|ok|yes to|run queued"),
    ("drop", r"drop|reject|deny|cancel"),
    ("hold", r"hold|pause|freeze|stop"),
    ("wake", r"wake|resume|unhold|unpause|continue"),
    ("give", r"give( the)? slot to|give|hand( the)? slot to|let"),
    ("tell", r"tell|ask|say to|message"),
    ("reply", r"answer|reply|choose|pick"),
    ("step_done", r"tick|mark( step)?|done with step|finish step|step done"),
    ("start", r"start|begin|work on"),
    ("park", r"park|shelve|set aside"),
    ("note", r"note|remember"),
    ("log", r"log"),
    ("handoff", r"hand ?off|hand over"),
    ("run", r"run"),
)


# A sentence is orders, cut at CUT, up to the first one that carries text: from there on it is that text, whole (_clauses).
CUT = re.compile(r"(?:;|,|\bthen\b|\band\b|\bbut\b(?=\s+(?:approve|allow|drop|reject|deny|cancel|hold|wake|tell|log|note|"
                 r"tick)\b))\s*", re.I)
TEXT_VERBS = ("tell", "reply", "note", "log", "handoff")
PLEASE = r"(?:\b(?:please|thanks|thank you|ok|okay|yes|sure|now|sessions)\b|[\s,.!?()])*"
TICK = rf"(?:{dict(VERB_WORDS)['step_done']})\s+(?:(?:off|step|t\d+)\s+)*\d+(?:\s+(?:of|on|in|for)\s+t\d+)?" \
    r"(?:\s+(?:as\s+)?(?:done|finished|complete)\b)?"
MORE = re.compile(rf"(?:{CUT.pattern})+(?:note\s+[\w.-]+\s*[:=]|{TICK}(?:\s*(?:{CUT.pattern})+(?:{TICK}|\d+))*{PLEASE}$)", re.I)
QID = re.compile(r"\bq\s?(\d+)\b", re.I)  # "q 4" too: the phone's box is also spoken to
TO = r"\s*(?:[-\u2013\u2014~]|\.{2,}|\u2026|(?:up )?(?:to|thru|through)\b)\s*"
# in an order both ends have their Q: "approve Q4 to 10% of users" and "approve Q4-2026" are no ranges
SPAN = re.compile(rf"\bq\s?(\d+){TO}q\s?(\d+)\b", re.I)
QIDS = re.compile(rf"(?:{SPAN.pattern}|{QID.pattern})(?:[\s,&+]+(?:{SPAN.pattern}|{QID.pattern}))*", re.I)
ALL = re.compile(r"\b(all|everything|every|everyone)\b", re.I)
EXCEPT = re.compile(r"\b(?:but(?:\s+not)?|except(?:ing)?(?:\s+for)?|excluding|other than|apart from|aside from|besides|"
                    r"without|minus|not(?! (?:just|only)\b)|never|\w+n['\u2019]t)\b", re.I)
ALL_BUT = re.compile(r"\s*(?:please\s+)?\w+ (?:everything|all)(?: sessions)?,? " + EXCEPT.pattern, re.I)
# What an order waits for. Not "before it runs" (now is before that; "not before" and "before that, ..." do wait), "after
# all", "when you can" or a value (msg=later).
COND = re.compile(r"(?<![\w=-])(?!(?:if|when|whenever|as soon as|once) (?:possible|you (?:can|could|like|please|(?:have|get) "
                  r"(?:(?:a|the) )?(?:chance|moment|minute|second|time)))\s*(?:[^\w\s]|please\b|thanks\b|$))"
                  r"(?:if|unless|until|till|when|whenever|once(?=\s+\w)|after(?!\s+all\s*(?:[^\w\s]|please\b|thanks\b|$))|"
                  r"(?:(?<=not )|(?<=never )|(?<=but )|(?<=only )|(?<=, )|(?<=; )|^)before(?=\s+\w)|"
                  r"as soon as|provided|later|tomorrow|tonight)(?![\w=-])", re.I)
SOME = re.compile(r"\b(?:from|by|with|since|than|like|named|called|older|newer)\b", re.I)  # "all from builder" is not all
RANGE = re.compile(rf"\bq\s?(\d+){TO}(?:q\s?)?(\d+)\b", re.I)
# an exception that means more numbers than it names: "from Q4", "Q4 up", "Q4+", "Q4 5", "Q4 > Q6", "between Q4 and Q6"
OPEN = re.compile(r"\bbetween\b|\bfrom\s+q\s?\d|\bq\s?\d+\s*(?:\+|,?\s*(?:up|on|down)(?:wards?)?\s*$|[\s/]\s*\d|"
                  r"[^\w\s,&/]+\s*q\s?\d)", re.I)
FINE = re.compile(r"[\w\s-]+?\s(?:(?:is|are|was|were|looks?)\s+(?:(?:all|now|very)\s+)?(?:green|good|fine|ok|okay|done|ready|"
                  r"safe|clean)|pass(?:ed|es)?)[\s.!]*", re.I)  # "approve all, tests are green" says why, it holds nothing back
UNREAD = "{verb} all but what? {x!r} names nothing that waits, or cannot be read. Nothing was done; say its id: {verb} all but Q4"
KEEP = re.compile(r"\b(?:keep|leave|skip|hold|wait|back|only|just|first|last|one)\b", re.I)
SLOT = re.compile(r"(?:(?:the|this|that|current|active|working) )*(?:slot|session|agent|claude|holder|it|him|her|them)|"
                  r"whoever .*", re.I)  # an address with no name in it: the slot holder
POLITE = re.compile(PLEASE, re.I)


def _verb(words: str) -> str:
    v = next((v for v, pat in VERB_WORDS if re.match(rf"\s*(please\s+)?({pat})\b", words, re.I)), "")
    if v in ("andon", "andon_clear") and ALL_BUT.match(words):
        return "hold" if v == "andon" else "wake"  # "stop everything but builder" is not the cord, which holds builder too
    return v


def _after_verb(verb: str, words: str) -> str:
    return re.sub(rf"^\s*(please\s+)?({dict(VERB_WORDS)[verb]})\b\s*", "", words, count=1, flags=re.I)


def _clauses(text: str) -> list:
    """[(verb or "", its words)]. A word that carries text (tell, answer, note, log, hand off; the cord with its reason)
    takes the rest of the sentence: what a text says is not an order. Only what keeps the record may follow a log line, a
    note or a handoff (MORE): "log tests green and tick 3", "log tests pass and note api-port: 8767". A piece with no verb
    that goes on with the order before it stays with it: a list ("approve Q1 and Q3"), an exception ("approve all, not
    Q2") or a condition ("approve Q4, if tests pass")."""
    out, at = [], 0
    for m in [*CUT.finditer(text), None]:
        cl, verb = text[at:m.start() if m else None].strip(), _verb(text[at:])
        if verb in TEXT_VERBS or verb == "andon" and not (
                m and POLITE.fullmatch(_after_verb(verb, cl)) and _verb(text[m.end():])):
            more = MORE.search(text, at) if verb in ("note", "log", "handoff") else None
            return out + [(verb, text[at:more.start() if more else None].strip())] + (
                _clauses(text[more.start():]) if more else [])
        before, words = out[-1] if out else ("", "")
        if cl and not verb and before and (COND.match(cl) or EXCEPT.match(cl) or QIDS.fullmatch(cl) or (
                before in ("approve", "drop", "hold", "wake", "give") and EXCEPT.search(words))):
            out[-1] = (before, f"{words}, {cl}")
        elif cl and not POLITE.fullmatch(cl):
            out.append((verb, cl))
        at = m.end() if m else at
    return out


def _split_except(words: str) -> tuple:
    """(what is wanted, what is held back, or None when nothing is): "all but Q2" is ("all ", " Q2")."""
    words = re.sub(r"\b(?:nothing|none|no one|nobody)\s+(?:but|except)\b", "", words, flags=re.I)  # nothing but Q2: Q2
    m = EXCEPT.search(words)
    return (words[:m.start()], words[m.end():]) if m else (words, None)


def _pieces(but: str) -> list:
    """What an exception lists, one by one; [""] for one that lists nothing."""
    return [x.strip() for x in re.split(r",|\bor\b|&", but) if not POLITE.fullmatch(x)] or [""]


def _ids(s: dict, words: str) -> set:
    """The queue items the words name by number; of a range ("Q4-Q6", "Q4 to Q6") all in it that wait."""
    out = {f"Q{int(n)}" for n in QID.findall(RANGE.sub("", words))}
    for a, b in RANGE.findall(words):
        low, high = sorted((int(a), int(b)))
        out |= {q["id"] for q in s["queue"] if q["status"] == "waiting" and low <= int(q["id"][1:]) <= high}
    return out


def _ordered(s: dict, words: str) -> list:
    """The queue items an order names; of a range its two ends (act() says why one cannot go) and all between that wait."""
    out: list = []
    for a, b, one in re.findall(f"{SPAN.pattern}|{QID.pattern}", words, re.I):
        low, high = sorted((int(a or one), int(b or one)))
        out += [f"Q{one}"] if one else sorted(
            {f"Q{low}", f"Q{high}"} | {q["id"] for q in s["queue"] if q["status"] == "waiting" and low <= int(q["id"][1:]) <= high},
            key=lambda x: int(x[1:]))
    return list(dict.fromkeys(out))


def _queued(s: dict, words: str) -> set:
    """The items the words name, by number, or, of those that wait, by a word of the string's name."""
    w = set(re.findall(r"[^\W_]+", words.lower())) - {"the", "one", "run", "string", "all", "and", "a"}
    return _ids(s, words) | {q["id"] for q in s["queue"] if q["status"] == "waiting"
                             and w & set(re.findall(r"[^\W_]+", q["string"].lower()))}


def _sweep(s: dict, verb: str, words: str, left: list, other: set) -> list:
    """Every waiting item, less those the sentence holds back or names elsewhere. An exception that cannot be read is
    refused with the whole sentence: the string the user meant to hold back must not run on a guess."""
    want, but = _split_except(words)
    if OPEN.search(RANGE.sub("", but or "")):
        raise ValueError(UNREAD.format(verb=verb, x=but.strip()))
    waits = {q["id"] for q in s["queue"] if q["status"] == "waiting"}
    if SOME.search(want) or _queued(s, re.sub(r"(?<![\w-])every(?:thing|one)?(?![\w-])", "", want, flags=re.I)):
        raise ValueError(f"which ones? {words!r} is not all of them. Nothing was done; name each: {verb} Q4 and Q5")
    kept = set(other)
    for x in ([] if but is None else _pieces(but)) + [x for x in left if KEEP.search(x) or _queued(s, x) & waits]:
        if FINE.fullmatch(x) and not any(p.search(x) for p in (EXCEPT, COND, KEEP, QID)):
            continue
        ids = _queued(s, x)
        if OPEN.search(RANGE.sub("", x)) or not ids <= waits or not ids and not any(x.lower() == n.lower() for n in
                                                                                    runner.all_strings()):
            raise ValueError(UNREAD.format(verb=verb, x=x))
        kept |= ids
    return [q["id"] for q in s["queue"] if q["id"] in waits - kept]


def _find_sessions(s: dict, words: str) -> list:
    """The sessions the words name, less the ones they hold back ("all sessions but builder")."""
    want, but = _split_except(words)
    if but is None:
        return _named_sessions(s, want)
    every, kept = ALL.search(want), []
    for x in _pieces(but):
        got = _named_sessions(s, x)
        if every and got in ([], ["slot"]):
            raise ValueError(f"all but which session? {x!r} names none. Nothing was done (deck sessions lists them)")
        kept += got
    return [k for k in _named_sessions(s, want + (" all sessions" if every else "")) if k not in kept]


def _named_sessions(s: dict, words: str) -> list:
    w = words.lower()
    if re.search(r"\b(slot holder|whoever has the slot|the editor)\b", w):
        return ["slot"]
    hits = []
    for sid, se in s["sessions"].items():
        if se.get("status") == "archived":
            continue
        label = (se.get("label") or "").lower()
        if (label and re.search(rf"(?<![\w-]){re.escape(label)}(?![\w-])", w)) or re.search(rf"\b{re.escape(sid[:8].lower())}", w):
            hits.append(sid)
    if not hits:
        kind = re.search(r"(?<![\w-])(cloud|desktop|local)(?:[ -]sessions?)?(?![\w-])", w)  # not in a name: "cloud-ops"
        kind = {"cloud": "cloud"}.get(kind[1], "desktop") if kind else ""
        pool = [k for k, v in s["sessions"].items() if v.get("status") != "archived" and (not kind or v.get("kind") == kind)]
        if kind or re.search(r"\b(all|every|each) sessions?\b", w):
            hits = pool
    return hits


def _told(s: dict, rest: str) -> tuple:
    """(session ids, message) of "builder to run the tests" and "builder: lint is red". The words up to "to" or "that"
    are the address only when they are nothing but names: in "builder the tests need to pass" they are the message.
    A message with no address is for the slot holder; an address that is no session's (ended, renamed, misheard) is
    refused with the whole sentence, never given to whoever holds the slot."""
    ref = "|".join([re.escape(x) for k, v in s["sessions"].items() for x in (v.get("label"), k[:8]) if x]
                   + ["slot holder", "whoever has the slot", "editor", "cloud", "desktop", "local", "all", "everyone",
                      "sessions?"])
    one = rf"(?:(?:the|all|every|each)\s+)*(?:{ref})(?![\w-])(?:\s+(?:sessions?|please)\b)*"
    names = re.match(rf"{one}(?:(?:[\s,&]|\band\b|{EXCEPT.pattern}){{1,6}}{one})*", rest, re.I)
    sids = _find_sessions(s, names.group(0)) if names else []
    to = re.match(r"(\s*)[,:]?\s*(not\s+)?(?:to|that)\s+(.+)", rest[names.end():], re.I | re.S) if sids else \
        re.match(r"([^,;]+?)\s+(not\s+)?(?:to|that)\s+(.+)", rest, re.I | re.S)
    if not sids:
        at = to or re.match(rf"\s*({one}(?=\s*[,:])|[\w.-]+(?=\s*:))", rest, re.I)  # "reviewer: lint is red"
        who = at.group(1).strip() if at else ""
        sids = _find_sessions(s, "all sessions" if who.lower() in ("all", "everyone", "everybody") else who or rest)
        if who and not sids and not SLOT.fullmatch(who):
            raise ValueError(f"tell whom? No session is called {who!r}. Nothing was done (deck sessions lists them; for "
                             f"the one that works now: tell the slot holder to ...)")
        sids = sids or ["slot"]
    return sids, ("do not " if to.group(2) else "") + to.group(3) if to else rest


def _answer(s: dict, aid: str, said: str) -> tuple:
    """(the answer, cards of the orders after it). An answer in the user's own words is everything they said; a question
    with options is answered by one of them, so orders may follow it ("answer A1 yes and approve Q4"), and answers to
    others ("A3 yes")."""
    asks = _c(s)["asks"]
    a = asks.get(aid) or {}
    for m in [None, *reversed([*CUT.finditer(said)])] if a.get("options") else []:
        with contextlib.suppress(ValueError):
            if _choice(a, said[:m.start()] if m else said) and not m:
                break
            more = said[m.end():]
            to = re.match(r"(a\d+)\b[\s,:=]*(.+)", more, re.I | re.S)
            if to and to.group(1).upper() in asks:
                more = "answer " + more
                other, words = asks[to.group(1).upper()], to.group(2)
                if other["options"]:  # "A3 was wrong" is no answer to A3, so it is the reason for this one
                    _reasoned(other, _answer(s, to.group(1).upper(), words)[0])
            cards, left, _ = _read(more, s)
            if not left:  # orders, or only "please"
                return said[:m.start()].strip(), cards
    return said, []


def _read(text: str, s: dict) -> tuple:
    """(cards, pieces that were not understood, lines the answer must say). ValueError: a condition, or an order
    over "all" that cannot be read for sure; then no part of the sentence is done."""
    out, left, say, sweeps = [], [], [], []
    names = {q["id"]: q["string"] for q in s["queue"]}
    for verb, cl in _clauses(text):
        had, rest = len(out), _after_verb(verb, cl) if verb else cl
        first = CUT.split(cl, maxsplit=1)[0]  # a text may name other tasks and asks further on
        one = _split_except(first)[0]  # "park all but T3" names no task to park
        tid = (re.search(r"\bt(\d+)\b", one, re.I) or [None, None])[1]
        aid = (re.search(r"\ba(\d+)\b", first, re.I) or [None, None])[1]
        when = COND.search(re.sub(r"^\S+", "", rest) if verb == "run" else cl) if verb else COND.match(cl) and " " in cl
        if verb not in (*TEXT_VERBS, "andon", "hold") and when:  # a string may be called "later"
            raise ValueError(f"plain words act at once, and {cl!r} sets a condition. Nothing was done; to wait for "
                             f"something: deck when CONDITION then WORDS")
        if verb in ("approve", "drop"):
            want, but = _split_except(rest)
            ids = QIDS.search(want)
            if ids and not ALL.search(want[:ids.start()]):
                if OPEN.search(RANGE.sub("", but or "")):
                    raise ValueError(f"not which ones? {but.strip()!r} cannot be read. Nothing was done; name the ones to {verb}")
                kept = _ids(s, but or "")
                out += [(verb, {"id": q}, f"{verb} {q} ({names.get(q, 'not in the queue')})")
                        for q in _ordered(s, ids.group(0)) if f"Q{int(q[1:])}" not in kept]
                rest = SPAN.sub("", want)
                if QID.search(want[ids.end():]) or RANGE.search(rest) or OPEN.search(rest):  # "Q4 or Q6", "Q4-6", "Q4+"
                    say.append(f"only {ids.group(0)} was read in {cl!r}; for more name each, or a range: {verb} Q4 to Q6")
                left += [but.strip()] if but and not kept else []
            elif ALL.search(want):
                sweeps.append((verb, rest))
                out.append(sweeps[-1])
        elif verb in ("hold", "wake", "give"):
            try:
                sids = _find_sessions(s, re.split(r"\sbefore\s", cl, flags=re.I)[0])  # "let builder edit before reviewer"
            except ValueError:
                if not re.match(r"\s*(please\s+)?(stop|halt)\b", cl, re.I):
                    raise
                sids = []
                out.append(("andon", {"text": cl}, f"andon: {cl}"))  # a stop that is not understood stops everything
            out += [(verb, {"id": sid}, f"{verb} {s['sessions'].get(sid, {}).get('label') or sid[:8]}") for sid in sids]
        elif verb == "tell" and rest:
            sids, msg = _told(s, rest)
            out += [("tell", {"id": sid, "text": msg}, f"tell {sid[:8]}: {msg}") for sid in sids]
        elif verb == "reply" and aid:
            choice, more = _answer(s, f"A{aid}", re.sub(r"^\s*a\d+[\s,:=]*(with\b)?\s*", "", rest, flags=re.I).strip())
            out += [("reply", {"id": f"A{aid}", "choice": choice}, f"answer A{aid}: {choice}"), *more]
            if more:
                continue
        elif verb == "step_done":
            n = re.search(r"\b(\d+)\b", re.sub(r"\bt\d+\b", "", one, flags=re.I))
            if n:
                out.append(("step_done", {"n": n[1], **({"task": f"T{tid}"} if tid else {})}, f"tick step {n[1]}"))
        elif verb in ("start", "park") and tid:
            out.append((verb, {"task": f"T{tid}"}, f"{verb} T{tid}"))
        elif verb == "note":
            m = re.match(r"([\w.-]+)\s*[:=-]\s*(.+)", rest, re.S)
            if m:
                out.append(("note", {"key": m.group(1), "text": m.group(2)}, f"note {m.group(1)}"))
        elif verb == "log":
            out.append((verb, {"text": rest or cl}, f"{verb}: {rest or cl}"))
        elif verb == "andon":
            why = rest.lstrip(" ,:;-") or cl
            out.append((verb, {"text": why}, f"{verb}: {why}"))
        elif verb == "andon_clear":
            out.append(("andon_clear", {}, "clear the andon"))
        elif verb == "handoff":
            m = re.match(r"(?:t\d+\s*)?[:-]?\s*(.+)", rest, re.I | re.S)
            out.append(("handoff", {"text": m.group(1) if m else rest, **({"task": f"T{tid}"} if tid else {})},
                        "handoff"))
        elif verb == "run" and rest:
            name, *more = rest.split()
            given = [x for x in more if "=" in x]
            out.append(("run", string_card(name, dict(x.split("=", 1) for x in given)), f"run string {' '.join([name, *given])}"))
        if len(out) == had:
            left.append(cl)
        elif verb in TEXT_VERBS or verb == "andon":
            say += [f"kept as text, not done: {cl[m.end():]!r} (to do it, say it by itself)"
                    for m in CUT.finditer(cl) if _verb(cl[m.end():])][:1]
    waiting = [q for q in s["queue"] if q["status"] == "waiting"]
    other = {c[1]["id"] for c in out if c not in sweeps and c[0] in ("approve", "drop")}
    for sweep in sweeps:
        ids, at = _sweep(s, *sweep, left, other), out.index(sweep)
        out[at:at + 1] = [(sweep[0], {"id": q}, f"{sweep[0]} {q} ({names[q]})") for q in ids]
        back = [f"{q['id']} ({q['string']})" for q in waiting if q["id"] not in {*ids, *other}]
        say += [f"left waiting: {', '.join(back)}"] if back else []
    return out, left, [f"-- not understood, left out: {x!r}" for x in left] + [f"-- {x}" for x in say]


def parse_words(text: str, s: dict) -> list:
    """Plain words to cards: [(verb, params, what it understood)]. ValueError as in _read."""
    return _read(text, s)[0]


def run_words(text: str, surface: str = "cli", go: bool = False) -> str:
    s = core.state()
    got, left, say = _read(text, s)
    if not got:
        return "\n".join(["understood nothing. Try: approve Q4, approve all but Q4, hold the cloud session, tell builder "
                          "to run tests, tick 3, start T5, note key: text, stop everything", *say])
    lines = []
    for verb, p, said in got:
        cli = f"deck do {verb} " + " ".join(f"{k}={v}" for k, v in p.items())
        if go:
            r = act(verb, p, surface)
            lines.append(f"{'ok ' if r['ok'] else 'NO '} {cli}\n    {act_text(r)}")
        else:
            lines.append(f"  {cli}    # {said}")
    return ("" if go else "would run (add --go):\n") + "\n".join(lines + say)


# ---------------- next actions, self-check ----------------

def now_for(s: dict, sid: str = "", r: str = "") -> list:
    """The 3 best things this caller may do now, each with the exact CLI line and MCP call."""
    r = r or role()
    out = []

    def add(why, cli, tool, args=None):
        out.append({"why": why, "cli": cli, "tool": tool, "args": args or {}})

    if r != "agent":
        for it in needs_you(s)[:3]:
            a = it["actions"][0]
            add(it["text"], f"deck do {a['verb']} " + " ".join(f"{k}={v}" for k, v in a["params"].items()),
                "deck_do", {"verb": a["verb"], "params": a["params"]})
        if not out:
            add("nothing waits on you; see what can start", "deck ready", "deck_tool", {"name": "deck_ready"})
        return out[:3]
    se = s["sessions"].get(sid, {})
    if s.get("andon"):
        add(f"the line is stopped: {s['andon']['text']}; read and plan only", "deck andon", "deck_brief")
    if se.get("status") == "held":
        add(f"you are held: {se.get('reason', '')}", "deck appeal TEXT", "deck_tool",
            {"name": "deck_appeal", "args": {"text": "why I should go on"}})
    for aid, a in _c(s)["asks"].items():
        if a.get("sid") == sid and a["status"] in ("answered", "defaulted") and not a.get("read"):
            add(f"The user's answer to {aid}: {a['answer']}", f"deck ask-max status {aid}", "deck_ask_status", {"id": aid})
    m = mail_for(s, sid)
    if m:
        add(f"{len(m)} message(s) for you, newest from {m[-1]['from']}", "deck mail", "deck_mail_read")
    t = core.session_task(s, sid)
    if not t:
        add("no task: pick one that can start", "deck ready", "deck_tool", {"name": "deck_ready"})
    else:
        nxt = core.next_step(t)
        if nxt and nxt[1].get("run"):
            add(f"{t['id']} step {nxt[0]} runs {nxt[1]['run']}", "deck next --go", "deck_next", {"go": True})
        elif nxt:
            add(f"{t['id']} step {nxt[0]}: {nxt[1]['text']}; do it, then tick it", f"deck step-done {nxt[0]}",
                "deck_step_done", {"n": nxt[0]})
        else:
            add(f"{t['id']} has every step done: close it", "deck done", "deck_done")
    return out[:3]


def now_text(items: list) -> str:
    return "\n".join(f"{i}. {x['why']}\n   {x['cli']}    (tool {x['tool']}" + (f" {json.dumps(x['args'])}" if x['args'] else "")
                     + ")" for i, x in enumerate(items, 1)) or "nothing to do"


def self_check(s: dict, sid: str) -> list:
    """What a session leaves open if it stops now. Empty = clean to stop."""
    open_ = []
    t = core.session_task(s, sid)
    if t:
        left = [f"{i}: {x['text']}" for i, x in enumerate(t["steps"], 1) if not x["done"]]
        if left:
            open_.append(f"{t['id']} has {len(left)} open step(s), first {left[0]}")
        se = s["sessions"].get(sid, {})
        ho = t.get("handoff") or {}
        if left and (not ho or (se.get("joined") and ho.get("t", "") < se["joined"])):
            open_.append(f"no handoff from you on {t['id']}: deck handoff TEXT before you stop")
    for aid, a in _c(s)["asks"].items():
        if a.get("sid") == sid and a["status"] == "open":
            open_.append(f"{aid} still waits on the user: {a['text'][:80]} (default {a['default']!r} at the deadline)")
    m = mail_for(s, sid)
    if m:
        open_.append(f"{len(m)} unread message(s): deck mail")
    return open_


# ---------------- attention budget and presence (this machine) ----------------

def _local(name: str, default):
    try:
        with open(store.path(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _put(name: str, data) -> None:
    store.write_text(store.path(name), json.dumps(data), 0o600)


def seen(surface: str) -> None:
    _put("presence.json", {"surface": surface, "t": time.time()})


def presence() -> dict:
    p = _local("presence.json", {})
    return {"surface": p.get("surface", ""), "ago_min": round((time.time() - p["t"]) / 60, 1) if p.get("t") else None}


def notify(text: str, urgent: bool = False) -> str:
    """Interrupt Max only within the hourly budget (urgent always). The rest waits for deck digest, and so does a push
    that did not go out: it used up the budget and was called pushed."""
    cfg = store.config()
    budget = int(cfg.get("attn_per_hour", 4))
    t = time.time()
    with _attention() as a:  # not held while pushing: that can take seconds
        a["sent"] = [x for x in a["sent"] if abs(t - x) < 3600]  # abs, here and below: the clock may have run ahead then
        now = urgent or len(a["sent"]) < budget
        if now:
            a["sent"].append(t)
        else:
            a["digest"].append({"t": t, "text": text})
    if not now:
        return "digest"
    p = presence()
    at_desk = p["surface"] in ("desktop", "web") and p["ago_min"] is not None and abs(p["ago_min"]) < 10
    url = cfg.get("push_url", "")
    if not url or at_desk:
        return "shown"
    with contextlib.suppress(Exception):
        import urllib.request  # here, not at the top: it costs every hook ~15 ms to load
        urllib.request.urlopen(urllib.request.Request(url, data=text.encode()[:1000], method="POST",
                               headers={"Title": "Deck", **({"Priority": "high"} if urgent else {})}), timeout=4)
        return "pushed"
    with _attention() as a:
        a["sent"] = [x for x in a["sent"] if x != t]
        a["digest"].append({"t": t, "text": text})
    return "digest"


@contextlib.contextmanager
def _attention():
    """attention.json, to change: one process at a time, or a line another one adds meanwhile is lost."""
    with store.lock("attention.lock"):
        a = _local("attention.json", {"sent": [], "digest": []})
        yield a
        _put("attention.json", a)


def digest(clear: bool = True) -> list:
    with _attention() as a:
        items = a["digest"]
        if clear:
            a["digest"] = []
    return items


# ---------------- surface tokens (capabilities) ----------------

def tokens() -> dict:
    return _local("control_tokens.json", {})


def make_token(surface: str) -> str:
    if surface not in ("phone", "web", "desktop"):
        raise ValueError("surface is phone, web or desktop")
    if runner.is_agent():
        raise ValueError("a session may not make surface tokens (the user only)")
    tk = {}
    with contextlib.suppress(FileNotFoundError, ValueError):
        with open(store.path("control_tokens.json"), encoding="utf-8") as f:  # held by another program: refused, as
            tk = json.load(f)  # writing without the tokens in it would end every one of them
    tok = secrets.token_urlsafe(18)
    _put("control_tokens.json", {**tk, tok: surface})
    return tok


def surface_of(tok: str) -> str:
    return tokens().get(tok or "", "")


# ---------------- helpers for the CLI ----------------

def diff_body(cwd: str = ".") -> str:
    try:
        st = subprocess.run(["git", "diff", "--stat"], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", timeout=10).stdout
        d = subprocess.run(["git", "diff"], cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10).stdout
    except (OSError, subprocess.SubprocessError) as e:
        return f"(no diff: {e})"
    return (st + "\n" + d)[:SHOW_BYTES]


def paths_to_globs(paths: list) -> list:
    out = []
    for p in paths:
        p = p.strip().strip('"')
        if not p:
            continue
        try:  # Windows: a path on another drive has no common path with this folder
            inside = os.path.isabs(p) and os.path.commonpath([os.path.abspath(p), os.getcwd()]) == os.getcwd()
        except ValueError:
            inside = False
        rel = os.path.relpath(p) if inside else p
        rel = rel.replace("\\", "/")
        out.append(rel.rstrip("/") + "/*" if os.path.isdir(p) else rel)
    return out


def classify_paste(text: str) -> list:
    """A pasted chunk of a session's reply, sorted into cards: steps, a decision, a handoff, or a note."""
    lines = [x.rstrip() for x in text.strip().splitlines() if x.strip()]
    steps = [re.sub(r"^\s*(?:\d+[.)]|[-*•]|\[ \])\s*", "", x) for x in lines if re.match(r"^\s*(?:\d+[.)]|[-*•]|\[ \])\s+", x)]
    body = " ".join(x.strip() for x in lines if not re.match(r"^\s*(?:\d+[.)]|[-*•]|\[ \])\s+", x))
    out = []
    if re.search(r"\b(decided|decision|we will|going with|chose)\b", body, re.I):
        out.append(("decide", {"text": body[:400]}))
    elif re.search(r"\b(next|left|remaining|todo|to do|still need|handoff|stopped at)\b", body, re.I):
        out.append(("handoff", {"text": (body + (" Left: " + "; ".join(steps) if steps else ""))[:900]}))
    elif body:
        out.append(("note", {"key": "paste-" + time.strftime("%m%d-%H%M"), "text": body[:900]}))
    for st in steps:
        out.append(("step", {"text": st[:200]}))
    return out
