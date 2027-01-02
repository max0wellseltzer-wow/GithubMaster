"""The rebirth rule, enforced where Deck cannot open the next session itself: cloud sessions, `auto_cycle` off,
or the live link down (desktop or cloud). The rule is live.bloated, the fixed one (handoff 3k + re-read 15k; the
replay on Max's 33 real sessions, 2026-12-07: it saves 48% of input-token cost, the task-sized need 41%).

At the Stop where the rule first says go: the session is sent back once to reply with only its handoff.
At the Stop after that reply: the handoff is saved (the task's, else handoff-REPO) and Max is told to start the next
session, which starts from it. From then on, each new prompt in this session is held once with the same word; the
same prompt sent again goes through (Max's override); a notice that no person typed is never held. A /clear or
compaction (context small again) ends it.
State: DECK_HOME/rebirth/SID.json. Off: config "rebirth_enforce": false.
"""
import hashlib
import json
import os
import re
import time

from deck.base import store

ASK = ("Deck: this session's context now costs more to carry than a fresh start. Reply with ONLY the handoff, at "
       "most 10 short lines, starting with the word HANDOFF:\nHANDOFF\nDone: what is finished (commits, PRs, files)\n"
       "Left: what is not, and why\nNext: the very first action for the next session\n"
       "Watch: a trap or open question (optional)\nDo no other work in this reply. Deck saves it for the next session.")


def on() -> bool:
    return store.config().get("rebirth_enforce", True) is not False


def _path(sid: str) -> str:
    return os.path.join(store.home(), "rebirth", (re.sub(r"[^\w-]", "", sid)[:64] or "x") + ".json")


def link_down() -> bool:
    """The live link did not answer this hook (live.hook_call marks it down for DECK_LIVE_RETRY seconds)."""
    try:
        return time.time() - os.path.getmtime(store.path("live_down")) < 120
    except OSError:
        return False


def load(sid: str) -> dict:
    d = store._read_json(_path(sid), {})
    return d if isinstance(d, dict) else {}


def _save(sid: str, d: dict) -> None:
    os.makedirs(os.path.dirname(_path(sid)), exist_ok=True)
    store._write_json(_path(sid), d)


def forget(sid: str) -> None:
    """The context was emptied: the hold on its prompts ends now, not at the next Stop."""
    if os.path.exists(_path(sid)):
        _save(sid, {})


def keep(sid: str, text: str, cwd: str) -> str:
    """Save the handoff where the next session's brief finds it; returns where."""
    from deck.base import core
    s = core.state()
    task = core.session_task(s, sid) or {}
    tid = task.get("id") if task.get("status") != "done" else None
    if tid:
        core.change("handoff", tid=tid, who=sid[:8], text=text)
        return f"task {tid}"
    from deck.lace import common
    repo = os.path.basename(common.root(cwd or os.getcwd()) or cwd or os.getcwd()) or "here"
    core.change("note_set", key=f"handoff-{repo}", text=text, tags=["handoff"], who=sid[:8])
    return f"note handoff-{repo}"


def stop(sid: str, ctx: int, big: bool, said: str, cwd: str = "") -> str:
    """The Stop hook's answer ('' for nothing)."""
    if not on() or not sid:
        return ""
    st = load(sid)
    if not big:
        if st and ctx and ctx < 0.5 * int(st.get("ctx") or 0):  # cleared or compacted: done
            _save(sid, {})
        return ""
    if st.get("saved"):
        return ""
    if not st.get("asked"):
        _save(sid, {"asked": time.time(), "ctx": ctx})
        return json.dumps({"decision": "block", "reason": ASK})
    from deck.handoff import cycle
    text = cycle.handoff_of(said) or said.strip()[:1500]
    where = keep(sid, text, cwd) if text else "nowhere (the reply was empty)"
    _save(sid, {**st, "saved": time.time(), "where": where, "ctx": ctx})
    try:  # every surface (phone, web, desktop tray, deck inbox) shows it until Max marks it seen
        from deck.base import core
        if sid in core.state()["sessions"]:  # off the board; a prompt typed here again brings it back
            core.change("session_archive", sid=sid, why=f"past its rebirth point; handoff in {where}")
        core.change("show_add", kind="rebirth", ref=sid[:8], who="deck", body=text[:1500],
                    why=f"{ctx // 1000}k context, past its rebirth point: start a new session (handoff in {where})")
    except Exception as e:  # noqa: BLE001 the handoff is saved either way
        from deck.base import errlog
        errlog.note("enforce show", e)
    return json.dumps({"systemMessage": f"deck ⟳ {sid[:8]}: {ctx // 1000}k context is past its rebirth point; its "
                                        f"handoff is saved ({where}). Start a new session: it begins from it."})


def prompt(sid: str, text: str) -> str:
    """The prompt hook's answer: a prompt in a session past its rebirth is held once ('' to let it through)."""
    if not on() or not sid:
        return ""
    st = load(sid)
    if st.get("asked") and not st.get("saved"):  # the handoff's turn was cut off (Esc) and Max went on: what this prompt
        _save(sid, {})  # is answered with is no handoff, so the next Stop asks anew
    if not st.get("saved"):
        return ""
    from deck.sessions import replies
    if replies.notice(text):  # an agent's result, a peer's message: nobody is there to send it a second time
        return ""
    h = hashlib.sha1(text.strip().encode("utf-8", "replace")).hexdigest()[:12]
    if h in st.get("let", []):
        return ""
    st["let"] = (st.get("let") or [])[-50:] + [h]
    _save(sid, st)
    return json.dumps({"decision": "block", "reason": (
        f"Deck: this session is past its rebirth point ({int(st.get('ctx') or 0) // 1000}k context; a fresh session "
        f"costs less from here). Its handoff is saved ({st.get('where', '')}): start a new session and it begins "
        "from it. To go on here anyway, send the same prompt again.")})
