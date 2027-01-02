"""The live link: Deck's CPU. A small server inside the Deck program holds the fast-moving state in memory (who
holds the slot, who waits, instructions waiting, each session's context size) and answers a hook in milliseconds,
so Deck can steer a session in the MIDDLE of a response, not only between prompts.

    deck live [--port 8766] [--public]   run it alone (the Deck window and `deck serve` start it for you)

The slot: many sessions work at once; ONE holds the slot of a repo (its lane; see LANES below). Only it does deep work (an edit, a shell write outside
temp folders, a git commit/push/merge/reset...) and only it is given Deck's instructions (`deck tell`). The others
read, search and plan. The slot passes at the holder's end of turn when anyone waits (a session with an
instruction waiting goes first), after DECK_SLICE seconds without a write (600), or when the holder goes quiet
(DECK_IDLE, 1800). A held or retired session never gets it.

Context size: the Stop hook measures the session's context from its transcript; when a fresh session would cost
less than going on (ski rental: rent paid above a fresh start's size reaches the price of one fresh start), Max is
told once, with `deck retire SID`, which prints the start of the fresh session (the brief, the handoff, the old
session's last words).

Every request carries the token (DECK_HOME/live_token, or DECK_LIVE_TOKEN) and is JSON, so no web page can reach
it through localhost. Cloud sessions reach it with DECK_LIVE_URL (a tunnel to this machine) and the token sent as
the X-Deck-Token header. A live link that cannot be reached never stops a session: the hook is silent, and does
not ask again for DECK_LIVE_RETRY seconds (60).
"""
import hmac
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
from contextlib import contextmanager, suppress

from deck.base import errlog, store
from deck.handoff import library, spine

PORT = 8766


knob = store.knob


def hhmm(t: float) -> str:
    return time.strftime("%H:%M", time.localtime(t))


# ---------------- the scheduler: pure changes to the RAM ----------------

LOCAL = None  # the Live answering in this process: hooks run inside the live link call it with no network at all
LOCAL_PORT = 0


def blank() -> dict:
    return {"slot": {}, "lanes": {}, "sessions": {}, "inbox": {}}


# ---------------- LANES: one slot per repo ----------------
# Two sessions in two repos never wait on each other: each repo (git work tree) is a lane with its own slot. The hook
# names the lane (hooks.lane_of: the git root of the files a call changes); ram["slot"] is the lane "" (no repo, or
# config "slot_per_repo": false), every other lane is ram["lanes"][ROOT]. The scheduler below works on ram["slot"]:
# `with lane(ram, KEY)` puts that lane's slot there while it runs, so every rule holds the same in every lane.
# A call that changes two repos needs both slots, taken in sorted order; no deadlock lasts, because a slot always
# passes at its holder's end of turn when someone waits.
# Across machines (config "lock_remote": "origin"): each time a lane's holder changes, the move is noted in
# ram["lane_moves"], and the live link (Live.ask, outside the scheduler) releases the old holder's git claim on that
# repo and pushes the new holder's (deck/sessions/claims.py). Every machine's hooks fence on the newest claim, so a cloud
# session and a desktop session in the same repo take turns with no tunnel between them.
MOVES_KEEP = 50

@contextmanager
def lane(ram: dict, key: str):
    """Run the scheduler on lane KEY's slot. Never nest two lanes, and never call tidy() inside one."""
    if not key:
        yield
        return
    home = ram["slot"]
    lanes = ram.setdefault("lanes", {})
    ram["slot"] = lanes.get(key) or {}
    before = ram["slot"].get("sid", "")
    try:
        yield
    finally:
        got, ram["slot"] = ram["slot"], home
        if got:
            lanes[key] = got
        else:
            lanes.pop(key, None)
        if got.get("sid", "") != before:  # for the git claims across machines (Live.claim_moves)
            moves = ram.setdefault("lane_moves", [])
            moves.append([key, before, got.get("sid", "")])
            del moves[:-MOVES_KEEP]


def lane_keys(ram: dict, sid: str = "") -> list:
    """Every lane ("" first); with SID, only the lanes it holds or waits in."""
    keys = [""] + sorted(ram.get("lanes") or {})
    if not sid:
        return keys
    return [k for k in keys if sid == _slot_of(ram, k).get("sid") or sid in (_slot_of(ram, k).get("waiting") or [])]


def _slot_of(ram: dict, key: str) -> dict:
    return ram["slot"] if not key else (ram.get("lanes") or {}).get(key) or {}


def home_lane(ram: dict, sid: str) -> str:
    """The lane a session works in now: the one it holds, else waits in, else the one it last wrote in."""
    mine = lane_keys(ram, sid)
    held = [k for k in mine if _slot_of(ram, k).get("sid") == sid]
    return (held or mine or [str((ram["sessions"].get(sid) or {}).get("lane") or "")])[0]


def _live(ram: dict, sid: str) -> bool:
    return (ram["sessions"].get(sid) or {}).get("state", "live") == "live"


def _rv(sid: str, dial: str, default):
    """A routed dial's value for this session (deck/handoff/route.py value); default when unrouted or unreadable."""
    try:
        from deck.handoff import route
        v = route.value(sid, dial, default)
        return default if v is None else v
    except (OSError, ValueError, TypeError):
        return default


PRIORITY = {"first": 0, "normal": 1, "last": 2}


def _give(ram: dict, sid: str, t: float, waiting: list) -> None:
    was = ram["slot"].get("sid", "")
    if was != sid:  # a renewal is not an event; a move is
        spine.add(ram, "slot", sid, t, was=was[:8])
    since = {w: v for w, v in (ram["slot"].get("since") or {}).items() if w != sid and w in waiting}
    epoch = ram["slot"].get("epoch", 0) + (was != sid)  # fencing: a holder's epoch goes stale the moment it moves
    at = ram["slot"].get("at", t) if was == sid else t
    if was and was != sid:  # slot time held, for the round-robin and fair-share algorithms (deck/handoff/route.py)
        old = ram["sessions"].setdefault(was, {"since": t, "ctx": 0, "state": "live"})
        old["held"] = round(float(old.get("held") or 0) + t - ram["slot"].get("at", t), 1)
        old["last_held"] = t
    closing = ram["slot"].get("closing") if was == sid else None  # a renewal keeps a gate that is running
    # a grant gets the plan's allotment; a renewal (each write) only keeps a slice ahead, never stretches the plan
    until = max(ram["slot"].get("until", 0), t + knob("DECK_SLICE", int(_rv(sid, "slot_slice", 600)))) if was == sid else t + allot(ram, sid)
    ram["slot"] = {"sid": sid, "until": until, "waiting": [w for w in waiting if w != sid],
                   "since": since, "epoch": epoch, "at": at, **({"closing": closing} if closing else {})}


def allot(ram: dict, sid: str) -> int:
    """The time slice: DECK_SLICE, or what the session's stated stages left need (DECK_STAGE each, at most DECK_SLICE_MAX)."""
    s = ram["sessions"].get(sid) or {}
    left = int(s.get("budget") or 0) - int(s.get("used") or 0)
    if left <= 0:
        return knob("DECK_SLICE", int(_rv(sid, "slot_slice", 600)))
    return min(left * knob("DECK_STAGE", 300), knob("DECK_SLICE_MAX", 1800))


def _left(ram: dict, w: str) -> int:
    """Stages still to go (5 when none were stated); a job past its stated plan counts as long."""
    se = ram["sessions"].get(w) or {}
    b, used = int(se.get("budget") or 5), int(se.get("used") or 0)
    return b - used if used <= b else 50


RECENT = 20
GAP = 30   # gap release (DECK_GAP): bench/coord/slot_gap.py, 4 sessions in 1 repo 58 -> 139 writes/h with PARK
SCOPE = "slot"  # "commit": edits claim files, only git moves take the slot (config slot_scope)
FILE_HOLD = 120  # commit scope: a file claim with no write this long while another waits is dropped
PARK = 120  # a queued write waits in the pre-tool hook this long (DECK_PARK) before it is refused


def note_files(s: dict, paths) -> None:
    """Remember the newest files a session touched (an LRU of RECENT paths)."""
    got = [p for p in (s.get("files") or []) if p not in paths]
    s["files"] = (got + [p for p in paths if p])[-RECENT:]


def hand_on(ram: dict, t: float) -> None:
    waiting = [w for w in ram["slot"].get("waiting", []) if _live(ram, w)]
    since = ram["slot"].get("since") or {}
    # Max's instructions first; then the scheduling algorithm the live state calls for (deck/handoff/route.py: deadline,
    # fifo, shortest job left aged by its wait (deck plan N), fair share, round robin...), shortest job first when
    # no rule matches; each DECK_AGE seconds waited counts as one stage less, so a long job is never starved.
    if waiting:
        from deck.handoff import route
        waiting, algo, why = route.order(ram, waiting, t)
        # routed dials: Max's instructions still first, then slot_priority, then a while_warm session whose cache is
        # still warm (seen in the last 5 minutes); the algorithm's order holds within each class (a stable sort)
        warm = lambda w: not (_rv(w, "schedule", "now") == "while_warm"  # noqa: E731
                              and t - (ram["sessions"].get(w) or {}).get("seen", 0) < 300)
        waiting = sorted(waiting, key=lambda w: (not ram["inbox"].get(w),
                                                 PRIORITY.get(_rv(w, "slot_priority", "normal"), 1), warm(w)))
        r = ram.setdefault("route", {})
        if r.get("policy", route.DEFAULT) != algo:
            spine.add(ram, "route", waiting[0], t, was=r.get("policy", route.DEFAULT), now=algo, why=why)
            r["policy"] = algo
        if algo == "auction":
            route.charge(ram, waiting, t)
        route.tally(ram, algo, t - since.get(waiting[0], t))
        _give(ram, waiting[0], t, waiting)
    else:
        if ram["slot"].get("sid"):
            spine.add(ram, "free", ram["slot"]["sid"], t)
        ram["slot"] = {"epoch": ram["slot"].get("epoch", 0)} if ram["slot"].get("epoch") else {}


def tidy(ram: dict, t: float) -> None:
    for s in ram["sessions"].values():
        if s.get("state", "live") == "live" and t - s.get("seen", 0) > knob("DECK_IDLE", 1800):
            s["state"] = "gone"
    for key in lane_keys(ram):
        with lane(ram, key):
            _tidy_slot(ram, t)


def _tidy_slot(ram: dict, t: float) -> None:
    slot = ram["slot"]
    holder = ram["sessions"].get(slot.get("sid", "")) or {}
    # Heartbeat, never a pid: every hook is a beat. A holder silent for DECK_HEARTBEAT seconds while others wait (it
    # crashed, was closed, or its machine slept) loses the slot; alone, it keeps it until the slice ends.
    # A tool that is running (a long build or test run sends no hook until it ends) gets DECK_TOOL_HEARTBEAT (900 s:
    # past the shell's 10-minute limit) before its silence counts.
    quiet = knob("DECK_TOOL_HEARTBEAT", 900) if holder.get("in_tool") else knob("DECK_HEARTBEAT", 300)
    silent = slot.get("waiting") and t - holder.get("seen", t) > quiet
    if slot.get("closing") and t - slot["closing"] > knob("DECK_CLOSE_WAIT", 10):  # a gate that hangs: pass anyway
        slot.pop("closing")
        spine.add(ram, "closed", slot.get("sid", ""), t, late=True)
        let_go(ram, slot.get("sid", ""), t)
        slot = ram["slot"]
    if slot.get("sid") and (slot.get("until", 0) < t or not _live(ram, slot["sid"]) or silent or gapped(ram, t)):
        hand_on(ram, t)


def _file_claim(ram: dict, s: dict, sid: str, paths: list, t: float) -> dict:
    """Commit scope (config slot_scope "commit"): an edit needs no slot, only that no other live session changed the
    same file in its open turn. Git moves (commit, push, merge, reset...) still take the slot."""
    for o, se in ram["sessions"].items():
        if o == sid or se.get("state", "live") != "live":
            continue
        clash = sorted(set(se.get("turn_files") or []) & set(paths))
        mine = set(s.get("turn_files") or [])
        # a cycle (it waits on a file this session holds) or a claim gone stale (DECK_FILE_HOLD s with no write)
        # would wait forever: this session takes the file, the other's claim on it is dropped
        if clash and (set(se.get("waits_on") or []) & mine
                      or t - float(se.get("last_write") or 0) > knob("DECK_FILE_HOLD", FILE_HOLD)):
            se["turn_files"] = [f for f in se.get("turn_files") or [] if f not in clash]
            spine.add(ram, "file_take", sid, t, frm=o[:8], file=clash[0][-60:])
            clash = []
        if clash:
            s["waits_on"] = clash
            spine.add(ram, "file_wait", sid, t, on=o[:8], file=clash[0][-60:])
            return {"deny": f"deck: {clash[0]} is mid-change in session {o[:8]} (its turn is open); "
                            "work on another file meanwhile. You are queued for it."}
    s.pop("waits_on", None)
    note_files(s, paths)
    s.update(in_tool=t, tools=int(s.get("tools") or 0) + 1, wrote=True, last_write=t)
    s["turn_files"] = sorted(set(s.get("turn_files") or []) | set(paths))[-40:]
    s.setdefault("first_write", t)
    return {"ok": True, "epoch": ram["slot"].get("epoch", 0), "scope": "commit"}


def gapped(ram: dict, t: float) -> bool:
    """Gap release (DECK_GAP seconds, 0 = off): a holder that has not written for DECK_GAP while someone waits is
    reading or thinking, not writing; the slot passes now, not at its end of turn. Not when the first waiter wants a
    file the holder wrote this turn (that file is mid-change). The holder queues again at its next write."""
    gap = knob("DECK_GAP", GAP)
    slot = ram["slot"]
    if gap <= 0 or not slot.get("waiting") or slot.get("closing"):
        return False
    h = ram["sessions"].get(slot.get("sid", "")) or {}
    if t - max(float(h.get("last_write") or 0), float(slot.get("at", t))) <= gap:  # counted from its grant too
        return False
    mine = set(h.get("turn_files") or [])
    first = next((w for w in slot["waiting"] if _live(ram, w)), "")
    if mine & set((ram["sessions"].get(first) or {}).get("wants") or []):
        return False
    spine.add(ram, "gap", slot["sid"], t, to=first[:8])
    return True


def touch(ram: dict, sid: str, t: float, **facts) -> dict:
    s = ram["sessions"].setdefault(sid, {"since": t, "ctx": 0, "state": "live"})
    if s.get("state") in ("gone", "ended", "archived"):
        s["state"] = "live"
    s.update(seen=t, **facts)
    tidy(ram, t)
    return s


def wait_for(ram: dict, sid: str, t: float) -> None:
    slot = ram["slot"]
    if not slot.get("sid"):
        _give(ram, sid, t, [])
    elif slot.get("sid") != sid and sid not in slot.setdefault("waiting", []):
        slot["waiting"].append(sid)
        slot.setdefault("since", {})[sid] = t


def want(ram: dict, sid: str, t: float):
    """None: the slot is this session's now. Else who holds it (the session itself when it may not hold it)."""
    if not _live(ram, sid):
        return sid
    slot = ram["slot"]
    if not slot.get("sid") or slot.get("sid") == sid:
        _give(ram, sid, t, slot.get("waiting", []))
        return None
    wait_for(ram, sid, t)
    return slot["sid"]


def let_go(ram: dict, sid: str, t: float, force: bool = False) -> None:
    slot = ram["slot"]
    if slot.get("sid") == sid and (force or slot.get("waiting")):
        hand_on(ram, t)
    elif sid in slot.get("waiting", []):
        slot["waiting"].remove(sid)


def slot_lines(state: dict) -> list:
    """One line per lane from the state op: the shared slot, then each repo whose slot is held or waited for."""
    out = []
    for key, sl in [("", state.get("slot") or {})] + sorted((state.get("lanes") or {}).items()):
        if key and not sl.get("sid") and not sl.get("waiting"):
            continue
        out.append(f"slot{' of ' + (os.path.basename(key.rstrip('/')) or key) if key else ''}: "
                   + (f"{sl['sid'][:8]} until {hhmm(sl['until'])}" if sl.get("sid") else "free")
                   + (f"; waiting: {', '.join(w[:8] for w in sl['waiting'])}" if sl.get("waiting") else ""))
    return out


def _leave(ram: dict, sid: str, t: float) -> None:
    """The session ends or is retired: out of every lane it holds or waits in."""
    for key in lane_keys(ram, sid):
        with lane(ram, key):
            let_go(ram, sid, t, force=True)


def slot_line(ram: dict, sid: str, key: str = "") -> str:
    slot = ram["slot"]
    of = f" of {os.path.basename(key.rstrip('/')) or key}" if key else ""
    if not slot.get("sid"):
        return f"slot{of} free: your first edit takes it"
    if slot["sid"] == sid:
        left = max(0, round((slot["until"] - time.time()) / 60))  # the lease (#60): what is left, and what renews it
        return f"the slot{of} is YOURS until {hhmm(slot['until'])}, {left} min left (each edit renews the lease)"
    if _rv(sid, "queued", "plan") == "wait":
        return (f"the slot{of} is held by {slot['sid'][:8]} until {hhmm(slot['until'])}; run `deck wait` now and spend no "
                "tokens until it is yours")
    return (f"the slot{of} is held by {slot['sid'][:8]} until {hhmm(slot['until'])}; do shallow work (read, search, "
            "plan, review) and your edit waits its turn, or run `deck wait` to wait for it with no tokens spent")


def op(ram: dict, name: str, sid: str, a: dict, t: float) -> dict:
    """One request. Hooks get {"hook": ...}; commands get {"text": ...}."""
    for k, v in blank().items():
        ram.setdefault(k, v)
    a = {k: v for k, v in a.items() if k != "_lock"} if not name.startswith("pool") else a
    if name == "beat":  # a tool starts: every hook is a heartbeat, and a running tool may be quiet for longer
        s = touch(ram, sid, t, in_tool=t)
        s["tools"] = int(s.get("tools") or 0) + 1
        return {}
    if name == "rent_top":  # why a bloated session bloated, by source: on its journal line and the board
        s = ram["sessions"].get(sid)
        if s is None:
            return {}
        s["rent_top"] = str(a.get("line") or "")[:200]
        spine.add(ram, "rent", sid, t, top=s["rent_top"])
        return {}
    if name == "fence_note":  # deck lock claimed or released: the hooks know at once
        from deck.sessions import claims
        claims._note(str(a.get("cwd") or ""), str(a.get("remote") or "origin"), a.get("got"))
        return {}
    if name == "write":
        s = touch(ram, sid, t)
        paths = [str(x) for x in (a.get("paths") or []) if x and not str(x).startswith("(")][:8]
        if paths:
            s["wants"] = paths
        git = any(str(x) == "(git history)" for x in (a.get("paths") or []))
        if paths and not git and (a.get("scope") or SCOPE) == "commit":
            return _file_claim(ram, s, sid, paths, t)
        keys = a.get("lanes") if a.get("lanes") is not None else [a["lane"]] if "lane" in a else [s.get("lane", "")]
        keys = sorted({str(k or "") for k in keys}) or [""]  # sorted: two sessions never take two lanes crosswise
        s["lane"] = keys[0]
        epoch = 0
        for key in keys:
            with lane(ram, key):
                holder = want(ram, sid, t)
                if holder is not None:
                    if holder == sid:
                        return {"deny": "deck: this session was retired; its work goes on in a fresh session. Stop and tell the user."}
                    return {"deny": f"deck: {slot_line(ram, sid, key)}. You are queued for it."}
                epoch = ram["slot"].get("epoch", 0)
        note_files(s, paths)
        s.update(in_tool=t, tools=int(s.get("tools") or 0) + 1, wrote=True, last_write=t)
        s["turn_files"] = sorted(set(s.get("turn_files") or []) | set(paths))[-40:]
        s.setdefault("first_write", t)  # an end without a handoff after this leaves one
        return {"ok": True, "epoch": epoch, "lanes": [k for k in keys if k]}
    if name == "after":
        s = touch(ram, sid, t)
        if a.get("file"):
            note_files(s, [str(a["file"])])
            if os.path.abspath(str(a["file"])).startswith(os.path.join(os.path.abspath(store.path("out")), "")):
                # the quality test of trim: Claude opened the whole output Deck cut, so the cut kept out too much
                sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
                sv["trim_reopened"] = sv.get("trim_reopened", 0) + 1
            if str(a["file"]) in (s.get("dropped_files") or []):
                # the quality test of a fresh start: a file the dropped context held is read again (counted once)
                s["dropped_files"].remove(str(a["file"]))
                sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
                sv["rebirth_reread"] = sv.get("rebirth_reread", 0) + 1
        if a.get("card_ask") and s.get("seen_lines"):
            # the quality test of the change-only card: Claude asked for the whole card after getting a change-only one
            sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
            sv["card_asked"] = sv.get("card_asked", 0) + 1
        s["tools"] = max(int(s.get("tools") or 0) - 1, 0)  # tools run side by side: quiet only when all are done
        if not s["tools"]:
            s.pop("in_tool", None)
        if a.get("trimmed"):  # shell output Deck cut before Claude read it (deck/handoff/trim.py)
            sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
            sv["trims"] = sv.get("trims", 0) + 1
            sv["trim_bytes"] = sv.get("trim_bytes", 0) + int(a["trimmed"])
        _effort(ram, s, sid, str(a.get("effort") or ""), t)
        if a.get("skill"):
            _skill(ram, s, str(a["skill"]))
        return {"say": _pop(ram, sid)}
    if name == "prompt":  # Max sent a prompt: before its first request, so an effort change is heard before it bills
        if a.get("ping") and (ram["sessions"].get(sid) or {}).get("pinging"):  # the keep-alive's own prompt
            ram["sessions"][sid]["ping_turn"] = True
            return {}
        s = touch(ram, sid, t)
        s.pop("ping_turn", None)
        s.pop("handoff_asked", None)  # its handoff's turn was cut off: what answers this prompt is no handoff, ask anew
        s.pop("in_tool", None)  # a new turn: no tool of the last one is still running (Esc, a declined prompt)
        s.pop("tools", None)
        if s.get("pings"):  # the quality test of the keep-alive: the pinged context was used again
            sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
            sv["ping_resumed"] = sv.get("ping_resumed", 0) + 1
        for k in ("rest_since", "pings", "pinged"):  # Max is back: the keep-alive stretch ends
            s.pop(k, None)
        _effort(ram, s, sid, str(a.get("effort") or ""), t)
        if s.get("warn") and not s.get("warn_told"):  # the status line keeps its mark until this turn's Stop
            s["warn_told"] = True
            return {"tell_max": s["warn"]}
        return {}
    if name == "next_skill":
        se = ram["sessions"].get(sid) or {}
        return {"next": next_skills(ram, [str(a["skill"])] if a.get("skill") else se.get("recent") or [se.get("skill", "")])}
    if name == "stop":
        if (ram["sessions"].get(sid) or {}).pop("ping_turn", None):  # a keep-alive ping's own turn: leave no trace
            return {"ping": True}
        s = touch(ram, sid, t, ctx=int(a.get("ctx") or 0), bloated=bool(a.get("bloated")), last=str(a.get("last") or ""))
        s.pop("in_tool", None)
        s.pop("tools", None)
        s.pop("turn_files", None)  # the turn is over: its files are no longer mid-change
        if a.get("tp"):
            s["tp"] = str(a["tp"])
        s["rest_since"] = t  # at rest from now: the keep-alive counts from here (deck/handoff/keepalive.py)
        if s.get("cycle_ctx") and s["ctx"]:  # every turn after a rebirth skips re-reading what was dropped
            sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
            sv["turns"] += 1
            sv["tokens"] += max(s["cycle_ctx"] - s["ctx"], 0)
        _effort(ram, s, sid, str(a.get("effort") or ""), t)
        said = [] if a.get("again") else _pop(ram, sid, at_stop=True)     # sent back once already: no loop
        if said:
            return {"block": said}
        over = ""
        if s.pop("wrote", False) and s.get("budget"):  # a turn that did deep work spent one stage of its plan
            s["used"] = int(s.get("used") or 0) + 1
            if s["used"] > s["budget"] and not s.get("over_told"):
                s["over_told"] = True
                spine.add(ram, "over", sid, t, stages=s["budget"], used=s["used"])
                over = (f"deck: {sid[:8]} stated {s['budget']} stage(s) and has spent {s['used']} turns; "
                        f"it goes to the back of the line when others wait (deck plan N restates it)")
        gate = {}
        if a.get("paused"):  # Claude Code's Stop lists work still running (a workflow under ultracode, a subagent): the
            # session is paused, not done (code.claude.com/docs/en/hooks, Stop input background_tasks). Its agents edit
            # under this session's id, so it keeps its slot, and no rebirth or handoff is due yet
            s["paused"] = t
            spine.add(ram, "paused", sid, t, tasks=int(a.get("paused") or 0))
            if s.get("warn") and not s.pop("warn_told", False):
                return {"tell_max": s.pop("warn") + (f"\n{over}" if over else "")}
            s.pop("warn", None)
            return {"tell_max": over} if over else {}
        s.pop("paused", None)
        for key in lane_keys(ram, sid) or [""]:
            with lane(ram, key):
                if ram["slot"].get("sid") == sid and ram["slot"].get("closing"):
                    pass  # a gate already runs for this turn: one is enough
                elif ram["slot"].get("sid") == sid and ram["slot"].get("waiting") and not a.get("no_gate"):
                    ram["slot"]["closing"] = t  # the freshness gate: card and open items first, then the slot passes
                    gate = {"close": True}
                else:
                    let_go(ram, sid, t)
        if s.get("warn"):  # shown to Max only (systemMessage): no tokens; once, at the prompt or here
            told = s.pop("warn_told", False)
            warn = s.pop("warn")
            if not told:
                return {"tell_max": warn + (f"\n{over}" if over else ""), **gate}
        # the turn is over and a fresh start is due: first the session writes its handoff (one short turn, sent back
        # once), then, at the Stop after it, Deck reborns it. ask=False (config handoff_ask): reborn at once.
        asked = bool(s.get("handoff_asked"))
        due = s["bloated"] and not s.get("told") and (asked or not a.get("again"))
        if over and not due:
            return {"tell_max": over, **gate}
        if due and a.get("ask") and not asked:
            s["handoff_asked"] = t
            spine.add(ram, "bloated", sid, t, ctx=s["ctx"])
            return {"handoff": True, **gate}
        if due:
            s["told"] = True
            if not asked:
                spine.add(ram, "bloated", sid, t, ctx=s["ctx"])
            return {"cycle": {"pid": s.get("pid", 0), "model": s.get("model", ""), "effort": s.get("effort", ""),
                              "app": bool(s.get("app")), "asked": asked},
                    "tell_max": f"deck ⟳ {sid[:8]}: {s['ctx'] // 1000}k context, reborn from its "
                    + ("own handoff" if asked else "card") + (f"\n{over}" if over else ""), **gate}
        return gate
    if name == "closed":  # the gate is green: the card is current and the open items are filed
        for key in lane_keys(ram, sid):
            with lane(ram, key):
                slot = ram["slot"]
                if slot.get("sid") == sid and slot.get("closing"):
                    spine.add(ram, "closed", sid, t, ms=round((t - slot.pop("closing")) * 1000, 1),
                              filed=str(a.get("filed") or "")[:80], card=bool(a.get("card")))
                    let_go(ram, sid, t)
        return {}
    if name == "end":
        if (ram["sessions"].get(sid) or {}).get("pinging"):  # a keep-alive ping's process ended, not the session
            return {}
        s = touch(ram, sid, t)
        s.update(state="ended", last=str(a.get("last") or s.get("last", "")))
        if a.get("reason") == "clear" and a.get("cwd"):  # /clear: the next session in this folder is its rebirth
            ram.setdefault("reborn", {})[str(a["cwd"])] = {"from": sid, "ctx": s.get("ctx", 0), "t": t}
        spine.add(ram, "end", sid, t)
        _leave(ram, sid, t)
        wrote = s.pop("first_write", 0)
        if a.get("forget"):  # a throwaway session (deck speed): no row left behind
            ram["sessions"].pop(sid, None)
            ram["inbox"].pop(sid, None)
        return {"wrote": wrote} if wrote else {}
    if name == "tell":
        target = _find(ram, str(a.get("to") or ""))
        if not target or not str(a.get("text") or "").strip():
            return {"text": "deck tell SID TEXT: no single live session matches", "code": 2}
        ram["inbox"].setdefault(target, []).append(str(a["text"]).strip())
        with lane(ram, home_lane(ram, target)):
            wait_for(ram, target, t)
        return {"text": f"for {target[:8]}: given at its next tool call while it holds the slot"}
    if name == "reborn_wait":  # Deck opened a successor window for sid: its first start in cwd takes sid's card
        s = touch(ram, sid, t)
        ram.setdefault("reborn", {})[str(a.get("cwd") or "")] = {"from": sid, "ctx": s.get("ctx", 0), "t": t,
                                                                 "opened": True}
        return {}
    if name == "retire":
        target = _find(ram, str(a.get("to") or ""))
        if not target:
            return {"text": "no single session matches", "code": 2, "last": ""}
        ram["sessions"][target]["state"] = "retired"
        spine.add(ram, "retire", target, t, swap=str(a.get("swap") or ""))
        _leave(ram, target, t)
        return {"text": f"retired {target[:8]}", "sid": target, "last": ram["sessions"][target].get("last", "")}
    if name.startswith("pool"):  # the warm pool lives in this process (it holds the workers' pipes)
        from deck.sessions import pool
        if name == "pool_up":
            return {"text": pool.POOL.up(int(a.get("n") or 1), str(a.get("model") or ""), str(a.get("effort") or ""),
                                         str(a.get("cwd") or ""))}
        if name == "pool_run":
            if a.get("after") or a.get("pair"):  # crossdock and symbiosis (deck/sessions/paid.py): off until Max turns them on
                go = pool.POOL.pair if a.get("pair") else lambda *x: pool.POOL.dock(str(a["after"]), *x)
                return {"text": go(str(a.get("text") or ""), str(a.get("model") or ""), str(a.get("effort") or ""),
                                   str(a.get("cwd") or ""))}
            return {"text": pool.POOL.run(str(a.get("text") or ""), str(a.get("model") or ""),
                                          str(a.get("effort") or ""), str(a.get("cwd") or ""), str(a.get("route_key") or ""))}
        if name == "pool_join":  # fan-in (deck split): the merge starts from every part's result
            return {"text": pool.POOL.join([str(x) for x in a.get("after") or []], str(a.get("text") or ""),
                                           str(a.get("model") or ""), str(a.get("effort") or ""), str(a.get("cwd") or ""))}
        if name == "pool_say":
            def cycled(w, old_ctx):
                with a.get("_lock") or threading.Lock():
                    spine.add(ram, "rebirth", w["id"], time.time(), ctx=old_ctx, life=w["lives"])
                    ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})["cycles"] += 1
            return {"text": pool.POOL.say(str(a.get("wid") or ""), str(a.get("text") or ""), cycled)}
        if name == "pool_down":
            return {"text": pool.POOL.down()}
        return {"rows": pool.POOL.rows()}
    if name in ("born", "pid", "pid_from") and (ram["sessions"].get(sid) or {}).get("pinging"):
        return {}  # the keep-alive's own process: not the session's pid, not a rebirth
    if name == "born":  # SessionStart: a /clear or a compaction is a rebirth; it starts from the old card
        src, cwd = str(a.get("source") or ""), str(a.get("cwd") or "")
        s = touch(ram, sid, t, cwd=cwd)
        wait = (ram.get("reborn") or {}).get(cwd) or {}
        # a /clear, or the window Deck opened for a rebirth (its first start in that folder): the old card comes along
        old = (ram.get("reborn") or {}).pop(cwd, None) if src == "clear" or (wait.get("opened") and src in (
            "startup", "")) else None
        if old and t - old["t"] < knob("DECK_REBIRTH_WINDOW", 600):
            s.update(lineage=old["from"], cycle_ctx=old["ctx"], bloated=False, told=False, ctx=0,
                     dropped_files=list((ram["sessions"].get(old["from"]) or {}).get("files") or []))
            spine.add(ram, "rebirth", sid, t, was=old["from"][:8], ctx=old["ctx"])
            ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})["cycles"] += 1
            return {"card_from": old["from"]}
        if src == "compact":  # the summary dropped what the card gave: the next prompt sends the whole card again
            s.update(cycle_ctx=s.get("ctx", 0), bloated=False, told=False, seen_lines={},
                     dropped_files=list(s.get("files") or []))
            spine.add(ram, "compact", sid, t, ctx=s.get("ctx", 0))
            return {"card_from": sid}
        return {}
    if name == "pid":  # the claude process behind a session: what a rebirth closes (none in the desktop app)
        s = touch(ram, sid, t)
        s["pid"] = int(a.get("pid") or 0)
        if a.get("app"):
            s["app"] = True
        return {}
    if name == "pid_from":  # a one-shot hook gives its parent; the walk runs here, off every hook's path
        from deck.handoff import cycle
        threading.Thread(target=lambda: _walk(sid, int(a.get("start") or 0), str(a.get("entry") or "")),
                         daemon=True).start()
        return {}
    if name == "saved":
        return {"saved": ram.get("saved", {})}
    if name == "model":
        s = touch(ram, sid, t)
        new = str(a.get("model") or "")
        if new and new != s.get("model"):
            spine.add(ram, "model", sid, t, was=s.get("model", ""), now=new, ctx=s.get("ctx", 0))
        s["model"] = new
        return {}
    if name == "plan":  # SLOP order 103: the bill is stated before the work, so the slot is decided before tokens burn
        s = touch(ram, sid, t)
        n = max(1, min(int(a.get("stages") or 1), 50))
        names = [str(x)[:80] for x in a.get("names") or []][:20]
        s.update(budget=n, used=0, stage_names=names, over_told=False)
        due = float(a.get("due") or 0)  # minutes from now; the deadline algorithm serves the nearest first
        if due > 0:
            s["due"] = t + due * 60
        if a.get("bid") is not None:  # the auction algorithm's offer, in priority points (route._auction)
            s["bid"] = max(0.0, float(a.get("bid") or 0))
        spine.add(ram, "plan", sid, t, stages=n, **({"due_min": due} if due > 0 else {}))
        say = [f"plan: {n} stage(s)" + (f", due {hhmm(s['due'])}" if due > 0 else "")]
        with lane(ram, home_lane(ram, sid)):
            got = _plan_slot(ram, sid, n, t, say)
        if got:
            return got
        if n > knob("DECK_FORK", 6):  # order 103(b): over-scope is a fork, not a gamble
            say.append(f"over {knob('DECK_FORK', 6)} stages is more than one turn: do the cheapest valuable slice now, "
                       "and put the rest in Deck (deck step add / deck handoff) for the next turn or session")
        return {"text": "; ".join(say)}
    if name == "route_policy":
        from deck.handoff import route
        tidy(ram, t)
        return {"text": "\n".join(route.policy_lines(ram, t)), "policy": (ram.get("route") or {}).get("policy", ""),
                "stats": (ram.get("route") or {}).get("stats", {})}
    if name == "seen":  # change-only card: which of these lines has this session not been given yet
        s = touch(ram, sid, t)
        import hashlib
        sl = _slot_of(ram, home_lane(ram, sid))
        others = sl.get("sid", sid) != sid or any(w != sid for w in sl.get("waiting", [])) or any(
            k != sid and v.get("state", "live") == "live" and t - v.get("seen", 0) < knob("DECK_HEARTBEAT", 300)
            for k, v in ram["sessions"].items())
        spent = not s.get("budget") or int(s.get("used") or 0) >= int(s["budget"])
        ask = ("BEFORE YOU WORK: state your stages, deck plan N \"stage; stage\" (Deck allots the slot before "
               "tokens burn)") if others and spent else ""  # order 103(a): only when the slot is shared
        lines = [str(x) for x in a.get("lines") or []] + [x for x in [next_line(ram, sid), ask] if x]
        h = {ln: hashlib.sha1(ln.encode()).hexdigest()[:12] for ln in lines}
        old = s.get("seen_lines") or {}
        old = old if isinstance(old, dict) else {k: "" for k in old}
        new = [ln for ln, k in h.items() if k not in old]
        keys = {_key(ln) for ln in h}  # a line whose kind is still on the card was replaced, not dropped
        gone = [lab for k, lab in old.items() if k not in h.values() and lab and lab not in keys
                and lab not in ("BEFORE YOU WORK", "LIKELY NEXT SKILL")]  # hints that end are not facts to take back
        s["seen_lines"] = {k: _key(ln) for ln, k in h.items()}
        sv = ram.setdefault("saved", {"turns": 0, "tokens": 0, "cycles": 0})
        sv["card_prompts"] = sv.get("card_prompts", 0) + 1
        sv["card_full"] = sv.get("card_full", 0) + int(a.get("full") or 0)
        sv["card_sent"] = sv.get("card_sent", 0) + (sum(len(x.encode()) + 1 for x in new + gone) + 40 if new or gone else 0)
        return {"new": new, "gone": gone}
    if name == "journal":  # (Live.ask answers this outside the lock; this is the same, for a bare RAM)
        return spine.catch_up(ram, store.path("journal.jsonl"), int(a.get("cursor") or 0), str(a.get("head") or ""),
                              int(a.get("n") or 200))
    if name == "give":  # Max preempts: the slot goes to this session now; the old holder waits first in line
        target = _find(ram, str(a.get("to") or ""))
        if not target or not _live(ram, target):
            return {"text": f"no live session {a.get('to')!r}", "code": 2}
        with lane(ram, home_lane(ram, target)):
            old = ram["slot"].get("sid", "")
            waiting = ([old] if old and old != target else []) + ram["slot"].get("waiting", [])
            _give(ram, target, t, waiting)
        return {"text": f"slot given to {target[:8]}" + (f"; {old[:8]} waits" if old and old != target else "")}
    if name == "yield":
        target = _find(ram, str(a.get("to") or "")) if a.get("to") else ram["slot"].get("sid", "")
        if target:
            for key in lane_keys(ram, target):
                with lane(ram, key):
                    if ram["slot"].get("sid") == target:
                        let_go(ram, target, t, force=True)
        return {"text": "slot passed on"}
    if name == "state":
        tidy(ram, t)
        if a.get("meter"):  # the status line's rate_limits: the account's real meter (deck/sessions/meter.py)
            from deck.sessions import meter
            meter.see(ram, a["meter"], t)
        return {"state": {"meter": _meter_line(ram), "slot": _slot_of(ram, home_lane(ram, sid) if sid else ""),
                          "lanes": ram.get("lanes") or {}, "inbox": {k: len(v) for k, v in ram["inbox"].items() if v},
                          "sessions": {k: {x: v.get(x) for x in ("state", "ctx", "bloated", "seen", "model", "effort", "warn", "budget", "due", "held", "skill", "pid", "cwd",
                                                                    "rent_top")}
                                       for k, v in ram["sessions"].items() if t - v.get("seen", 0) < 86400},
                          "next_skill": ", ".join(x["skill"] for x in next_skills(
                              ram, (ram["sessions"].get(sid) or {}).get("recent") or [(ram["sessions"].get(sid) or {}).get("skill", "")], 2))
                          if sid else ""}}
    if name == "meter":  # the Deck window's meter strip
        return {"meter": ram.get("meter") or {}}
    if name in ("archive_view", "archived", "unarchived"):  # deck/handoff/archive.py: who is busy; out of the line
        from deck.handoff import archive
        return archive.live_op(ram, name, sid, a, t)
    if name == "lib_find":
        return {"text": "\n".join(map(library.line, library.find(str(a.get("text") or ""), str(a.get("kind") or ""))))
                or "(nothing in the library matches)"}
    if name == "lib_get":
        e = library.entry(str(a.get("text") or ""))
        return {"text": library.page(e, int(a.get("page") or 1)) if e else "nothing in the library by that name"}
    return {"text": f"live: unknown op {name}", "code": 2}


def _plan_slot(ram: dict, sid: str, n: int, t: float, say: list) -> dict:
    """A stated plan in the session's lane: a much shorter job waiting goes first; else the slot is allotted."""
    slot = ram["slot"]
    if slot.get("sid") == sid:
        short = sorted((w for w in slot.get("waiting", []) if _live(ram, w)
                        and (ram["sessions"].get(w) or {}).get("budget") and _left(ram, w) * 2 < n),
                       key=lambda w: (not ram["inbox"].get(w), _left(ram, w)))
        if short:  # a job under half this one waits: it goes first, before this one spends a token
            spine.add(ram, "preempt", sid, t, by=short[0][:8], stages=n)
            _give(ram, short[0], t, [sid] + [w for w in slot["waiting"] if w != short[0]])
            ram["slot"]["since"][sid] = t  # it waits from now, and ages like any waiter
            return {"text": f"plan: {n} stages; {short[0][:8]}'s shorter job takes the slot first. Do shallow work "
                            "(read, plan) now; your edits wait their turn (deck wait).", "preempted": True}
        slot["until"] = t + allot(ram, sid)
        say.append(f"the slot is yours until {hhmm(slot['until'])} ({knob('DECK_STAGE', 300) // 60} min a stage)")
    else:
        say.append("shorter jobs get the slot first, a long wait moves you up")
    return {}


def _meter_line(ram: dict) -> str:
    if not ram.get("meter"):
        return ""
    from deck.sessions import meter
    return meter.line(ram)


def route_op(snap: dict, name: str, sid: str, a: dict) -> dict:
    """Routing (deck/handoff/route.py) off the RAM lock: a decision reads the ledger from disk. snap holds the meter and
    this session's facts, copied under the lock."""
    from deck.handoff import route
    sess = snap.get("session") or {}
    if name == "route_task":
        text = str(a.get("text") or "")
        have = route.opened(sid)
        if have and (have.get("text") or not text):
            return {"route": have["route"], "kind": have["kind"], "new": False}
        warm = bool(sess.get("seen")) and time.time() - float(sess.get("seen") or 0) < 300
        ctx = {"cwd": str(a.get("cwd") or sess.get("cwd") or ""), "cache_warm": warm and bool(sess.get("ctx")),
               "ctx_tokens": int(sess.get("ctx") or 0), "bloated": bool(sess.get("bloated")),
               "current": {k: sess.get(k) for k in ("model", "effort") if sess.get(k)},
               "source": str(a.get("source") or ""),
               "boss": _boss_next(sid)}
        got = route.decide(text, sid, ctx)
        if got.get("teacher", {}).get("ask"):
            from deck.sessions import teacher
            teacher.ask(text, got["kind"], got["risk"], {}, got["teacher"]["why"])
        return {"route": got["route"], "kind": got["kind"], "risk": got["risk"], "why": got["why"], "new": True}
    if name == "route_close":
        def go():
            try:
                route.close(sid, str(a.get("transcript") or ""), int(a.get("start") or 0), a.get("result"), snap)
            except Exception as e:  # noqa: BLE001 a bad row never stops the live link
                errlog.note("route close", e)
        th = threading.Thread(target=go, daemon=True)
        th.start()
        if a.get("wait"):
            th.join()
        return {}
    return {}


def _key(line: str) -> str:
    """A card line's kind: GOAL, NEXT, HANDOFF, UNCOMMITTED in ..., the head."""
    return line.split(":", 1)[0][:60] if ":" in line[:80] else line[:60]


RECENT = 3  # skill-maestro phase.py: the last 3 skills used vote, the newest weighs 1, then 1/2, 1/3


def _skill(ram: dict, s: dict, name: str) -> None:
    """Library routing without a model (skill-maestro's hindsight): count which skill follows which, across sessions."""
    prev = s.get("skill", "")
    if prev == name:
        return
    s["skill"] = name
    if prev:
        row = ram.setdefault("trans", {}).setdefault(prev, {})
        row[name] = row.get(name, 0) + 1
    s["recent"] = ([name] + [x for x in s.get("recent", []) if x != name])[:RECENT]


def next_skills(ram: dict, after, n: int = 3) -> list:
    """The likely next skills after the last ones used (a name, or the newest-first list), from what sessions on
    this machine used next. p is the weighted share of the votes; seen is how many times it followed."""
    recent = [after] if isinstance(after, str) else list(after)
    votes, seen = {}, {}
    for k, prev in enumerate(x for x in recent[:RECENT] if x):
        row = (ram.get("trans") or {}).get(prev) or {}
        total = sum(row.values()) or 1
        for nxt, c in row.items():
            if nxt in recent[:1]:
                continue  # the skill in use now is not a prediction
            votes[nxt] = votes.get(nxt, 0) + c / total / (1 + k)
            seen[nxt] = seen.get(nxt, 0) + c
    total = sum(votes.values()) or 1
    return [{"skill": k, "p": round(v / total, 2), "seen": seen[k]}
            for k, v in sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


def next_line(ram: dict, sid: str) -> str:
    """The card's routing line, when the history is strong enough to say anything (seen twice, p 0.3)."""
    s = ram["sessions"].get(sid) or {}
    got = [x for x in next_skills(ram, s.get("recent") or [s.get("skill", "")]) if x["seen"] >= 2 and x["p"] >= 0.3]
    # names only: a share that moves with other sessions' use is not news to this one
    return ("LIKELY NEXT SKILL: " + ", ".join(x["skill"] for x in got)
            + f" (what sessions here used after {s.get('skill', '')}; deck lib get NAME)") if got else ""


def _walk(sid: str, start: int, entry: str = "") -> None:
    from deck.handoff import cycle
    pid, app = cycle.find(start, entry) if start else (0, False)
    if (pid or app) and LOCAL is not None:
        LOCAL.ask("pid", sid, {"pid": pid, "app": app})


def _effort(ram: dict, s: dict, sid: str, lvl: str, t: float) -> None:
    """Hooks carry effort.level. A change empties the prompt cache: the next turn re-reads the whole context at the
    cache-write price. On a big context, Max hears it (status line, and once at Stop) with the cheaper path."""
    if not lvl:
        return
    old = s.get("effort", "")
    s["effort"] = lvl
    if old and old != lvl:
        s.pop("warn_told", None)
        spine.add(ram, "effort", sid, t, was=old, now=lvl, ctx=s.get("ctx", 0))
        if s.get("ctx", 0) >= knob("DECK_SWITCH_ASK", int(_rv(sid, "switch_ask", store.config().get("switch_ask_tokens", 60000)))):
            # a cache write costs 1.25x input, a cache read 0.1x: this one turn costs 12.5 normal turns of re-reading
            s["warn"] = (f"deck: effort {old} -> {lvl} on {sid[:8]} emptied its cache; the next turn re-writes "
                         f"{s['ctx'] // 1000}k tokens at the write price (12.5x a normal turn's read). Cheaper next "
                         f"time: deck swap {sid[:8]} --effort {lvl} (a fresh session reads a ~1.5 KB card)")


def _boss_next(sid: str) -> bool:
    """Is the next step of this session's task a boss fight (deck boss)? False on any trouble."""
    try:
        from deck.base import core
        nxt = core.next_step(core.session_task(core.state(), sid))
        return bool(nxt and nxt[1].get("boss"))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _pop(ram: dict, sid: str, at_stop: bool = False) -> list:
    """Instructions go to the slot holder only: one session at a time is commanded. The inbox dial at_stop keeps
    them for the turn's end (no mid-turn interruption)."""
    holds = any(_slot_of(ram, k).get("sid") == sid for k in lane_keys(ram, sid))
    if not holds or (not at_stop and _rv(sid, "inbox", "mid_turn") == "at_stop"):
        return []
    return ram["inbox"].pop(sid, [])


def _find(ram: dict, part: str) -> str:
    hits = [k for k in ram["sessions"] if part and k.startswith(part)]
    return hits[0] if len(hits) == 1 else ""


# ---------------- context size (the bloat rule) ----------------

def _size(ln: bytes, seen: list) -> int | None:
    try:
        m = json.loads(ln)
        msg = m.get("message") or {}
        u, mid = msg.get("usage"), msg.get("id")
        if m.get("type") != "assistant" or not isinstance(u, dict) or mid in seen:
            return None
        seen.append(mid)
        del seen[:-50]
        return sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    except (ValueError, TypeError, AttributeError):
        return None


def contexts(transcript: str) -> list:
    """Context size of each billed turn, deduped by message id (a streamed message repeats its usage).
    Kept in DECK_HOME/ctx/ with the byte offset read so far: each Stop reads only what was added."""
    import hashlib
    cache = os.path.join(store.path("ctx"), hashlib.sha1(transcript.encode()).hexdigest()[:16] + ".json")
    c = store._read_json(cache, None)
    c = c if isinstance(c, dict) and isinstance(c.get("out"), list) and isinstance(c.get("seen"), list) else {}
    try:
        with open(transcript, "rb") as f:
            off = c.get("off", 0) if c.get("path") == transcript else 0
            if off > os.fstat(f.fileno()).st_size:
                off = 0
            if not off:
                c = {"path": transcript, "out": [], "seen": []}
            f.seek(off)
            data = f.read()
    except OSError:
        return []
    end = data.rfind(b"\n") + 1  # a line still being written waits for the next Stop
    for ln in data[:end].splitlines():
        if b'"usage"' in ln:
            n = _size(ln, c["seen"])
            if n is not None:
                c["out"].append(n)
    c["off"] = off + end
    try:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        store._write_json(cache, c)
    except OSError:
        pass
    return c["out"]


def bloated(ctx: list, handoff: int = 3000, reread: int = 15000, at: float = 1.15) -> bool:
    """Ski rental: every turn re-reads its context at the cache-read price (0.1); a fresh start costs one cache write
    (1.25) of its smaller context. Retire once the extra rent since the last big drop reaches one fresh start."""
    if len(ctx) < 2:
        return False
    start = max([i for i in range(1, len(ctx)) if ctx[i] < 0.7 * ctx[i - 1]], default=0)
    fresh = ctx[0] + handoff + reread
    return sum(0.1 * max(c - fresh, 0) for c in ctx[start:]) >= at * fresh  # at: the rebirth_at dial (1.15 = 1.25 - 0.1)


def last_words(transcript: str, size: int = 600) -> str:
    try:
        with open(transcript, encoding="utf-8", errors="replace") as f:
            rows = f.readlines()[-200:]
    except OSError:
        return ""
    for ln in reversed(rows):
        try:
            msg = json.loads(ln).get("message") or {}
        except (ValueError, AttributeError):
            continue
        if isinstance(msg, dict) and msg.get("role") == "assistant" and isinstance(msg.get("content"), list):
            text = " ".join(p.get("text", "") for p in msg["content"] if isinstance(p, dict) and p.get("type") == "text")
            if text.strip():
                return text.strip()[-size:].encode("utf-8", "replace").decode("utf-8")
    return ""


# ---------------- the server ----------------

def token() -> str:
    env = os.environ.get("DECK_LIVE_TOKEN")
    if env:
        return env
    p = store.path("live_token")
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return ""


def make_token() -> str:
    t = token()
    if t:
        return t
    t = secrets.token_urlsafe(24)
    p = store.path("live_token")
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(t)
    return t


class Live:
    """The RAM: one lock; every answer comes from memory."""

    def __init__(self, keep: str = ""):
        self.lock, self.ram, self.keep, self.dirty = threading.Lock(), blank(), keep, False
        self.claims_q, self.claimed = None, {}  # git claims across machines (claim_moves): lane -> sid that holds it
        if keep:
            old = store._read_json(keep, None)
            if isinstance(old, dict) and all(isinstance(old.get(k), dict) for k in blank()):
                self.ram = old
            threading.Thread(target=self._saver, daemon=True).start()
            j, last = self.ram.setdefault("journal", {}), spine.tail(store.path("journal.jsonl"))
            if last and last["seq"] > j.get("seq", 0):  # RAM lost or older than the file: the chain goes on from it
                j.update(seq=last["seq"], head=last["h"], ring=[last], out=[])
            for sess in self.ram["sessions"].values():  # a ping cut off by a restart is over
                for k in ("pinging", "ping_turn"):
                    sess.pop(k, None)
            if not (os.environ.get("DECK_KEEPALIVE") or os.environ.get("DECK_NO_KEEPALIVE")):  # parked caches stay warm
                from deck.handoff import keepalive
                threading.Thread(target=keepalive.loop, args=(self,), daemon=True).start()
            from deck.handoff import archive  # finished sessions leave the board even when no hook comes
            threading.Thread(target=archive.loop, daemon=True).start()

    def _saver(self) -> None:
        while True:
            time.sleep(1)
            if self.dirty:
                with self.lock:
                    out = spine.take_out(self.ram)
                    snap, self.dirty = json.loads(json.dumps(self.ram)), False
                try:
                    spine.append(store.path("journal.jsonl"), out)
                except OSError:  # the disk said no: the events go back, for the next second
                    with self.lock:
                        j = self.ram.setdefault("journal", {})
                        j["out"] = out + j.get("out", [])
                        self.dirty = True
                try:
                    store._write_json(self.keep, snap)
                except OSError:  # not saved, so still to save: the next second tries again
                    self.dirty = True

    def flush(self) -> None:
        """Write the RAM and the journal now (a reload must not lose the last second)."""
        if not self.keep:
            return
        with self.lock:
            out = spine.take_out(self.ram)
            snap, self.dirty = json.loads(json.dumps(self.ram)), False
        try:
            spine.append(store.path("journal.jsonl"), out)
            store._write_json(self.keep, snap)
        except OSError:
            pass

    def ask(self, name: str, sid: str, a: dict) -> dict:
        if name in ("lib_find", "lib_get"):  # disk reads: never hold up the slot
            return op({}, name, sid, a, time.time())
        if name in ("route_task", "route_close"):  # ledger reads: off the lock, from a copy of what they need
            with self.lock:
                snap = json.loads(json.dumps({"meter": self.ram.get("meter") or {},
                                              "session": (self.ram.get("sessions") or {}).get(sid) or {}}))
            return route_op(snap, name, sid, a)
        if name == "journal":  # RAM under the lock; a gap or a hash check reads the file outside it
            with self.lock:
                snap = {"journal": {k: (list(v) if k in ("ring", "out") else v)
                                    for k, v in (self.ram.get("journal") or {}).items()}}
            return spine.catch_up(snap, store.path("journal.jsonl"), int(a.get("cursor") or 0), str(a.get("head") or ""),
                                  int(a.get("n") or 200))
        if name == "fence":  # its own lock and a background reader: never under the RAM lock
            from deck.sessions import claims
            return {"deny": claims.fence(sid, str(a.get("cwd") or ""), str(a.get("remote") or "origin"))}
        if name.startswith("pool"):  # worker starts and rebirths take time: the pool has its own lock
            return op(self.ram, name, sid, dict(a, _lock=self.lock), time.time())
        with self.lock:
            if name != "state":
                self.dirty = True
            got = op(self.ram, name, sid, a, time.time())
            moves = self.ram.pop("lane_moves", None) or []
        # a holder whose claim was lost (another machine held the repo then) claims again at its next granted write
        moves += [[k, "", sid] for k in got.get("lanes") or [] if self.claimed.get(k) != sid] if got.get("ok") else []
        if moves:
            self.claim_moves(moves)
        return got

    def claim_moves(self, moves: list) -> None:
        """Lanes that changed holder: release the old holder's git claim on that repo, push the new one's (config
        lock_remote). One background worker, in order; a failed push leaves the fence to the next reading."""
        remote = store.config().get("lock_remote")
        if not remote:
            return
        import queue
        if self.claims_q is None:
            self.claims_q = queue.Queue()
            threading.Thread(target=self._claimer, daemon=True).start()
        for m in moves:
            if not os.path.exists(os.path.join(m[0], ".git")):
                continue  # a folder lane of a split repo (config slot_split): one git claim per repo can't split
            if m[2]:
                self.claimed[m[0]] = m[2]  # asked for; the worker corrects it to what git says
            self.claims_q.put((*m, str(remote)))

    OWED_RETRY = 60  # seconds after which a release that did not go through is tried again

    def _claimer(self) -> None:
        import queue
        from deck.sessions import claims
        # (lane, remote) -> who let go of it here while the remote could not be told: there it still holds the lane, and
        owed: dict = {}  # keeps every machine out, this one too, until the claim lapses
        while True:
            try:
                key, old, new, remote = self.claims_q.get(timeout=self.OWED_RETRY if owed else None)
            except queue.Empty:
                for (key, remote), sid in list(owed.items()):
                    with suppress(Exception):
                        claims.release(sid, key, remote)
                        del owed[key, remote]
                continue
            try:
                if old:
                    if self.claimed.get(key) == old:
                        self.claimed.pop(key, None)
                    owed.setdefault((key, remote), old)
                if (key, remote) in owed:
                    if owed[key, remote] != new:
                        claims.release(owed[key, remote], key, remote)
                    del owed[key, remote]
                if new:
                    won = claims.claim(new, key, remote).get("won")
                    if self.claimed.get(key) == new and not won:
                        self.claimed.pop(key, None)
            except Exception as e:  # noqa: BLE001 no network, no remote: the fence reads what is there
                if new and self.claimed.get(key) == new:  # asked for again at the next write
                    self.claimed.pop(key, None)
                sys.stderr.write(f"deck claims {key}: {e}\n")
            finally:
                self.claims_q.task_done()


def server(port: int = PORT, public: bool = False, secret: str = ""):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # only the live link pays for this
    secret = secret or make_token()
    live = Live(store.path("live_ram.json") if port == PORT else "")

    def refuse(h, code: int) -> None:
        """The body is read before the refusal: a connection closed on unread bytes is reset, and the caller then sees a
        dropped link where it was told 403 (Windows CI 2026-12-24). At most 1 MB, for at most a second."""
        with suppress(OSError, ValueError):
            h.connection.settimeout(1)
            h.rfile.read(max(0, min(int(h.headers.get("Content-Length") or 0), 1 << 20)))
        h.send_error(code)

    def answer(h) -> None:
        if not hmac.compare_digest((h.headers.get("X-Deck-Token") or "").encode(), secret.encode()):
            refuse(h, 403)
            return
        if (h.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
            refuse(h, 415)
            return
        try:
            n = int(h.headers.get("Content-Length") or 0)
        except ValueError:
            h.send_error(400)
            return
        if h.path.startswith("/hook/"):  # Claude Code's own HTTP hook: no process started, Deck already in memory
            try:
                pp = h.headers.get("X-Deck-PPID") or ""
                raw = _hook(h.path[6:], h.rfile.read(n), int(pp) if pp.isdigit() else 0)
            except Exception as e:  # fail open: an empty 200 lets Claude Code go on
                errlog.note("http hook", e, quiet=True)
                raw = b"{}"
        else:
            try:
                body = json.loads(h.rfile.read(n) or b"{}")
                out = live.ask(str(body.get("op")), str(body.get("sid") or ""), body.get("args") or {})
            except Exception as e:  # one bad request never stops the live link
                errlog.note("live op", e, quiet=True)
                out = {"text": f"live error: {e}", "code": 1}
            raw = json.dumps(out).encode()
        h.send_response(200)
        h.send_header("Content-Type", "application/json")
        h.send_header("Content-Length", str(len(raw)))
        h.end_headers()
        h.wfile.write(raw)

    # One buffered write and no Nagle: headers and body sent apart stall ~100 ms on Windows (delayed ACK).
    handler = type("LiveHandler", (BaseHTTPRequestHandler,), {"do_POST": answer, "log_message": lambda *_: None,
                                                              "disable_nagle_algorithm": True, "wbufsize": -1})
    class Link(ThreadingHTTPServer):
        # The stdlib queue is 5. Hooks of several sessions arrive at once; while the CPU is busy the accept loop
        # lags, a full queue drops a hook's connect, its 0.1 s probe times out and the link is marked down for 60 s
        # (hooks lost). Measured 2026-12-07 in the cloud, 4 CPUs with 6 busy loops: 20 of 20 routing tests lost a
        # hook with 5, 0 of 20 with 128 (tests/test_live.py Backlog).
        request_queue_size = BACKLOG

    srv = Link(("0.0.0.0" if public else "127.0.0.1", port), handler)
    srv.daemon_threads = True
    srv.live = live
    global LOCAL, LOCAL_PORT
    LOCAL, LOCAL_PORT = live, srv.server_address[1]
    return srv


HOOK_EVENTS = ("pre-tool", "post-tool", "post-fail", "stop", "prompt", "end", "model-pre", "model-post", "statusline", "session-start",
               "compact", "notify")


def _hook(event: str, body: bytes, ppid: int = 0) -> bytes:
    """One HTTP hook, answered in this process. Any failure answers 200 with no body: Deck never blocks Claude."""
    if event not in HOOK_EVENTS:
        return b""
    from deck.handoff import hooks
    from deck.run import runner
    runner.FROM.session = True
    try:
        data = hooks.clean(json.loads(body or b"{}"))
        if ppid:
            data["_ppid"] = ppid  # deckfast's parent: the walk to the claude process starts here
        out = hooks.handle(event, data)
        if out:
            from deck import effects  # counted as on the command path (deck/effects.py)
            effects.note(event, data, out)
        return (out or "").encode()
    except Exception as e:  # noqa: BLE001
        errlog.note(f"hook {event}", e)
        return b""
    finally:
        runner.FROM.session = False


def start_background(port: int = PORT) -> str:
    """Start the live link in this process (the Deck window, `deck serve`). Quiet when one already runs."""
    try:
        srv = server(port)
    except OSError:
        return f"live link already running on 127.0.0.1:{port}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    watch_code(srv, port)  # new code on disk: this window hands the link to a fresh live link
    return f"live link on 127.0.0.1:{port}"


# ---------------- the client ----------------

def url() -> str:
    return (os.environ.get("DECK_LIVE_URL") or f"http://127.0.0.1:{PORT}").rstrip("/")


def call(name: str, sid: str = "", wait_ms: int = 0, **args) -> dict:
    """One round trip. Loopback skips any HTTP proxy. Raises OSError when the live link cannot be reached."""
    from deck.handoff import fastlink
    where = fastlink.target()
    if LOCAL is not None and where and where[1] == LOCAL_PORT:  # inside the live link: straight to RAM
        return LOCAL.ask(name, sid, args)
    if where and fastlink.token() == token():  # loopback: one raw socket, no urllib
        got = fastlink.raw(name, sid, (wait_ms or knob("DECK_LIVE_WAIT_MS", 400)) / 1000, args)
        if isinstance(got, dict):
            return got
    import urllib.request  # a remote link (or an odd answer) takes the full client
    u = url() + "/op"
    loop = (urllib.parse.urlparse(u).hostname or "") in ("127.0.0.1", "localhost", "::1")
    opener = urllib.request.build_opener(*([urllib.request.ProxyHandler({})] if loop else []))
    req = urllib.request.Request(u, data=json.dumps({"op": name, "sid": sid, "args": args}).encode(),
                                 headers={"Content-Type": "application/json", "X-Deck-Token": token()})
    with opener.open(req, timeout=(wait_ms or knob("DECK_LIVE_WAIT_MS", 400 if loop else 1500)) / 1000) as r:
        return json.loads(r.read() or b"{}")


def _spawn() -> bool:
    """Start the live link in the background when this machine's own one is down (not a remote one). Once a minute."""
    if os.environ.get("DECK_LIVE_URL") and not url().startswith(("http://127.0.0.1", "http://localhost")):
        return False
    if store.config().get("live_autostart") is False or os.environ.get("DECK_NO_AUTOSTART"):
        return False
    mark = store.path("live_spawned")
    try:
        if time.time() - os.path.getmtime(mark) < 60:
            return False
    except OSError:
        pass
    try:
        with open(mark, "w") as f:
            f.write(str(time.time()))
        pr = _launch(urllib.parse.urlparse(url()).port or PORT)
        pr.returncode = 0  # detached on purpose and never waited on: dropping it must not warn "still running"
        with open(mark, "w") as f:
            f.write(str(pr.pid))
        return True
    except (OSError, ValueError):
        return False


def _launch(port: int, public: bool = False):
    """A detached live link running the code on disk now."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    code = f"import sys; sys.path.insert(0, {root!r}); from deck.sessions import live; live.serve_forever({port}, {bool(public)})"
    log = _launch_log()
    args = dict(cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    try:
        if os.name != "nt":
            return subprocess.Popen([sys.executable, "-P", "-B", "-c", code], start_new_session=True, **args)
        # CREATE_NO_WINDOW (its own console, never shown, so its git children flash nothing) | CREATE_NEW_PROCESS_GROUP, and out of the hook's job object: Claude Code may close
        # that job when the hook ends, and the link must outlive the hook that started it
        try:
            return subprocess.Popen([sys.executable, "-P", "-B", "-c", code], creationflags=0x08000000 | 0x200 | 0x01000000,
                                    **args)
        except OSError:  # the job does not allow breakaway
            return subprocess.Popen([sys.executable, "-P", "-B", "-c", code], creationflags=0x08000000 | 0x200, **args)
    finally:
        if log is not subprocess.DEVNULL:
            log.close()


def _launch_log():
    """DECK_HOME/live.log: a link that dies at start leaves its reason here (kept under 256 KB)."""
    try:
        p = store.path("live.log")
        if os.path.isfile(p) and os.path.getsize(p) > 256_000:
            os.replace(p, p + ".old")
        return open(p, "ab")
    except OSError:
        return subprocess.DEVNULL


def code_stamp(root: str = "") -> str:
    """Name, size and change time of every .py file of Deck: a pull or an edit changes it."""
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    seen = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if f.endswith(".py"):
                try:
                    st = os.stat(os.path.join(d, f))
                except OSError:
                    continue
                seen.append(f"{os.path.relpath(os.path.join(d, f), root)}:{st.st_size}:{st.st_mtime_ns}")
    return "|".join(seen)


def watch_code(srv, port: int, public: bool = False, root: str = "", every: float = 0) -> threading.Thread:
    """Reload: when Deck's code changes on disk (git pull, pip install -e), the live link saves its RAM, closes,
    and starts again from the new code, so Max never restarts it. DECK_RELOAD_EVERY seconds between looks (3);
    DECK_NO_RELOAD turns it off."""
    every = every or knob("DECK_RELOAD_EVERY", 3)

    def run() -> None:
        was = code_stamp(root)
        while not getattr(srv, "closing", False):
            time.sleep(every)
            now = code_stamp(root)
            if now == was:
                continue
            time.sleep(min(every, 1))  # a pull writes many files: wait until they settle
            if code_stamp(root) != now:
                continue
            srv.reloading = True
            live = getattr(srv, "live", None)
            if live is not None:
                with live.lock:
                    spine.add(live.ram, "reload", "", time.time())
                live.flush()
            srv.shutdown()
            srv.server_close()
            global LOCAL
            if LOCAL is live:
                LOCAL = None
            srv.relaunched = _launch(port, public)
            return

    th = threading.Thread(target=run, daemon=True)
    if not os.environ.get("DECK_NO_RELOAD"):
        th.start()
    return th


def hook_call(name: str, sid: str, **args) -> dict:
    """call() for a hook: {} when the live link is down, and no second wait for DECK_LIVE_RETRY seconds.

    Block A5 (2026-12-07, Max's PC, link down): hooks took 0.8 to 5 s. On Windows nothing refuses a connect to a
    closed loopback port; it times out (0.4 s a try). The urllib path took that timeout for "busy, not down", never
    marked the link down, and paid it on every call; after a spawn it retried 10 times. Now a 0.1 s probe decides,
    a failed probe marks the link down at once, and a spawn is waited on for at most SPAWN_WAIT seconds in all."""
    down = store.path("live_down")
    try:
        if time.time() - os.path.getmtime(down) < knob("DECK_LIVE_RETRY", 60):
            return {}
    except OSError:
        pass
    from deck.handoff import fastlink

    def mark() -> dict:
        try:
            with open(down, "w") as f:
                f.write(str(time.time()))
        except OSError:
            pass
        return {}
    if fastlink.target() and not _listening(fastlink.target()):  # our own loopback link, and nothing listens
        if fastlink.held():  # yet it holds its port: busy past both tries, not down; never mark it or start a second
            return {}
        if not _spawn():
            return mark()
        t_end = time.time() + SPAWN_WAIT
        while time.time() < t_end:
            time.sleep(0.05)
            if fastlink.up(PROBE):
                break
        else:
            return {}  # starting: not marked down, so the next hook finds it up
    try:
        return call(name, sid, **args)
    except (OSError, ValueError) as e:
        refused = isinstance(getattr(e, "reason", e), ConnectionRefusedError)
        local = (urllib.parse.urlparse(url()).hostname or "") in ("127.0.0.1", "localhost", "::1")
        if local and not refused:  # a busy link that timed out once is not down
            return {}
        return mark()


BACKLOG = 128  # connections the live link's queue holds before a connect is dropped (see server())
PROBE = 0.1  # s: a connect to a listening loopback port takes well under 1 ms, also on Windows
PROBE_AGAIN = 0.6  # s: a probe that timed out (Windows: a closed port; anywhere: a full accept backlog) tries once more


def _listening(where) -> bool:
    """Something listens there. Refused: no (Linux, at once). A timeout is either a closed port on Windows or a busy
    link whose accept backlog is full (seen in the parallel test run: a link marked down while it was up), so it is
    tried once more, longer; still nothing: no. A closed Windows port then costs 0.7 s once a minute, not per call."""
    import socket
    for wait in (PROBE, PROBE_AGAIN):
        try:
            socket.create_connection(where, timeout=wait).close()
            return True
        except ConnectionRefusedError:
            return False
        except OSError:
            continue
    return False
SPAWN_WAIT = 0.5  # s: the most a hook waits, in all, for a link it just started


def serve_forever(port: int = PORT, public: bool = False) -> int:
    for i in range(int(knob("DECK_BIND_TRIES", 20))):  # a reload: the old link may hold the port a moment longer
        try:
            srv = server(port, public)
            break
        except OSError as e:
            if i == int(knob("DECK_BIND_TRIES", 20)) - 1:
                print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} deck live link: port {port} not free: {e}", flush=True)
                return 1
            time.sleep(0.5)
    print(f"deck live link on {srv.server_address[0]}:{srv.server_address[1]} (Ctrl+C stops it)")
    watch_code(srv, srv.server_address[1], public)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
