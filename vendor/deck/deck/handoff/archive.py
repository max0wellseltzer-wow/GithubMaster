"""Auto-archive: sessions whose work is over leave the board by themselves; one command brings any of them back.

A session is archived when one of these holds (first match wins):
  reborn      a /clear started its successor in the same folder (the live link's lineage)
  retired     deck retire / deck swap moved its task to a fresh session
  handed off  its task got a handoff after it joined, and another session joined that task after the handoff
  task done   the task it worked on is done
  stopping    it ended or has been quiet DECK_ARCHIVE_IDLE seconds, after a Stop, with nothing open and nothing
              uncommitted in its folder

and never when any of these holds (checked first): it holds the slot or waits for it, an instruction waits for it,
a tool of its is running, it was active in the last DECK_ARCHIVE_GRACE seconds, its transcript has open items not
filed in Deck, Max held it (or a task switch parked it), or Max restored it once (keep).

Reversible: the session's status, reason and card stay in the archive record; `deck archive restore SID` (or the
session's own next hook, when it is resumed) puts it back as it was. The card is written at archive time when the
last Stop left none, so a restore or a fresh start always has one. No model, no tokens.
"""
import calendar
import os
import threading
import time

from deck.base import core, errlog, store

_LAST = [0.0]
_RUNNING = threading.Lock()


knob = store.knob


def epoch(t: str) -> float:
    """core's time (UTC, "%Y-%m-%d %H:%M:%S") as epoch seconds; 0 when empty or odd."""
    try:
        return float(calendar.timegm(time.strptime(t, "%Y-%m-%d %H:%M:%S")))
    except (TypeError, ValueError):
        return 0.0


def system_hold(reason: str) -> str:
    """A hold Deck itself made because the work moved on: the only holds archive may touch."""
    r = reason or ""
    if r.startswith("retired") or r.startswith("swapped to"):
        return "retired"
    if r.endswith(" is done"):
        return "done"
    return ""


# ---------------- the live link's side (pure changes to its RAM) ----------------

def live_op(ram: dict, name: str, sid: str, a: dict, t: float) -> dict:
    from deck.handoff import spine
    if name == "archive_view":  # what only the live link knows: who is busy, who was reborn as whom
        from deck.sessions import live
        slots = [live._slot_of(ram, k) for k in live.lane_keys(ram)]  # every lane: a holder anywhere is busy
        return {"slot": ram.get("slot", {}).get("sid", ""), "waiting": [w for sl in slots for w in sl.get("waiting", [])],
                "holders": [sl["sid"] for sl in slots if sl.get("sid")],
                "inbox": [k for k, v in ram.get("inbox", {}).items() if v], "t": t,
                "sessions": {k: {x: v.get(x) for x in ("state", "seen", "rest_since", "tp", "lineage", "in_tool", "cwd")}
                             for k, v in ram.get("sessions", {}).items()}}
    se = ram.get("sessions", {}).get(sid)
    if name == "archived":  # out of the slot's line and the keep-alive; its next hook brings it back (touch)
        if se is not None:
            se["state"] = "archived"
        from deck.sessions import live
        for k in live.lane_keys(ram):
            sl = live._slot_of(ram, k)
            if sid in sl.get("waiting", []):
                sl["waiting"].remove(sid)
        spine.add(ram, "archive", sid, t, why=str(a.get("why") or "")[:80])
        return {}
    if name == "unarchived":
        if se is not None and se.get("state") == "archived":
            se["state"] = "gone"
        spine.add(ram, "restore", sid, t)
        return {}
    return {"text": f"archive: unknown op {name}", "code": 2}


# ---------------- facts and the verdict ----------------

def _git(cwd: str, cache: dict) -> list | None:
    """Uncommitted files in cwd, read now; None when the folder is not on this machine."""
    if cwd not in cache:
        from deck.handoff import card
        cache[cwd] = card._git_changed(cwd, wait=True) if cwd and os.path.isdir(cwd) else None
    return cache[cwd]


def _card(sid: str) -> tuple:
    p = os.path.join(store.path("cards"), f"{sid}.md")
    try:
        with open(p, encoding="utf-8") as f:
            return os.path.getmtime(p), f.read()
    except OSError:
        return 0.0, ""


def facts(s: dict, view: dict, now: float, git: dict | None = None) -> dict:
    """One row of facts per session in Deck's state. view is the live link's archive_view ({} when it is down)."""
    from deck.handoff import closure
    git = {} if git is None else git
    lv = view.get("sessions") or {}
    child = {}
    for k, v in lv.items():
        if v.get("lineage"):
            child[v["lineage"]] = k
    tasks = {t["id"]: t for t in s["tasks"]}
    out = {}
    for sid, se in s["sessions"].items():
        ls = lv.get(sid) or {}
        task = tasks.get(se.get("task") or "")
        joined = epoch(se.get("joined", ""))
        last = max(float(ls.get("seen") or 0), epoch(se.get("seen", "")), joined)
        f = {"sid": sid, "status": se.get("status", ""), "reason": se.get("reason", ""), "keep": bool(se.get("keep")),
             "task": (task or {}).get("id", ""), "task_done": bool(task and task["status"] == "done"),
             "holder": sid in (view.get("holders") or [view.get("slot")]), "waiting": sid in (view.get("waiting") or []),
             "inbox": sid in (view.get("inbox") or []), "in_tool": bool(ls.get("in_tool")),
             "state": ls.get("state", ""), "idle": max(now - last, 0), "stopped": bool(ls.get("rest_since")),
             "cwd": se.get("cwd") or ls.get("cwd") or "", "successor": child.get(sid, ""), "handed_to": ""}
        h = (task or {}).get("handoff") or {}
        if h and epoch(h.get("t", "")) >= joined:
            worked = float(ls.get("rest_since") or 0) or last  # its last Stop; an end hook later is not work
            after = [k for k, v in s["sessions"].items() if k != sid and v.get("task") == f["task"]
                     and epoch(v.get("joined", "")) >= max(epoch(h["t"]), worked - 5)]
            f["handed_to"] = after[0] if after else ""
        nxt = f["successor"] or f["handed_to"]
        f["same_cwd"] = bool(nxt) and (s["sessions"].get(nxt) or lv.get(nxt) or {}).get("cwd", "") == f["cwd"]
        out[sid] = f
        if not verdict(dict(f, open=[], uncommitted=[]))[0]:
            f.update(open=[], uncommitted=[])  # kept on the cheap facts alone: no transcript or git read
            continue
        tp = ls.get("tp") or ""
        items = closure.open_items(tp) if tp else []
        have = {x["text"].lower() for x in (task or {}).get("steps", [])} | {
            x.lower() for k, n in s["notes"].items() if k == f"open-{sid[:8]}" for x in n["text"].split("; ")}
        f["open"] = [x for x in items if x.lower() not in have]
        changed = _git(f["cwd"], git)
        if changed is None:  # not this machine's folder: the card from its last Stop says what was uncommitted
            mt, text = _card(sid)
            changed = [ln for ln in text.splitlines() if ln.startswith("UNCOMMITTED")] if mt else None
        f["uncommitted"] = changed
    return out


def verdict(f: dict) -> tuple:
    """(archive?, why). Pure: the same facts always give the same answer."""
    if f["status"] == "archived":
        return False, "already archived"
    for k, why in (("keep", "The user restored it"), ("holder", "holds the slot"), ("waiting", "waits for the slot"),
                   ("inbox", "an instruction waits for it"), ("in_tool", "a tool of its is running")):
        if f[k]:
            return False, why
    if f["open"]:
        return False, f"{len(f['open'])} open item(s) not in Deck: {f['open'][0][:60]}"
    sys_hold = system_hold(f["reason"]) if f["status"] == "held" else ""
    if f["status"] == "held" and not sys_hold:
        return False, f"held: {f['reason'] or 'by the user'} (the user decides)"
    if f["state"] == "live" and f["idle"] < knob("DECK_ARCHIVE_GRACE", 120):
        return False, "active just now"
    dirty = f["uncommitted"] is None or bool(f["uncommitted"])
    carried = (f["successor"] or f["handed_to"]) and f["same_cwd"]  # the tree goes on with the next session
    if f["successor"]:
        return (True, f"reborn as {f['successor'][:8]}") if carried or not dirty else \
            (False, "reborn elsewhere, uncommitted work left here")
    if sys_hold == "retired":
        return True, "retired: its task goes on in a fresh session in the same folder"
    if f["handed_to"]:
        return (True, f"handed off: {f['handed_to'][:8]} took {f['task']}") if carried or not dirty else \
            (False, "handed off, uncommitted work left here")
    if dirty:
        return False, ("its folder is not on this machine and it left no card" if f["uncommitted"] is None
                       else f"uncommitted: {', '.join(f['uncommitted'][:3])}")
    if f["task_done"]:
        return True, f"its task {f['task']} is done"
    ended = f["state"] in ("ended", "gone", "retired")
    if (ended or f["idle"] >= knob("DECK_ARCHIVE_IDLE", 1800)) and f["stopped"]:
        return True, "stopping point: quiet after a Stop, nothing open, nothing uncommitted"
    return False, "still working" if not ended else "ended mid-turn (no Stop)"


# ---------------- doing it ----------------

def _view() -> dict:
    from deck.sessions import live
    try:
        got = live.call("archive_view", wait_ms=1500)
        return got if "sessions" in got else {}
    except OSError:
        return {}


def _snap_if_old(sid: str, f: dict, view: dict) -> None:
    """The way back: a card as of now when the last Stop left none (or an older one)."""
    from deck.handoff import hooks
    ls = (view.get("sessions") or {}).get(sid) or {}
    mt, _ = _card(sid)
    if not mt or mt < float(ls.get("rest_since") or 0) - 1:
        hooks._snap(sid, ls.get("tp") or "", f["cwd"])


def sweep(apply: bool = True, now: float | None = None) -> list:
    """Judge every session in Deck; archive the ones that are done. Returns [(sid, archived?, why)] for all."""
    from deck.sessions import live
    view = _view()
    now = float(view.get("t") or 0) or (now if now is not None else time.time())
    s = core.state()
    rows = []
    for sid, f in facts(s, view, now).items():
        go, why = verdict(f)
        rows.append((sid, go, why))
        if go and apply:
            _snap_if_old(sid, f, view)
            core.change("session_archive", sid=sid, why=why)
            try:
                live.call("archived", sid, why=why)
            except OSError:
                pass
    return rows


def restore(sid: str) -> str:
    from deck.sessions import live
    out = core.change("session_restore", sid=sid)
    full = core._sid(core.state(), sid)
    try:
        live.call("unarchived", full)
    except OSError:
        pass
    return out


def soon() -> None:
    """From a hook inside the live link: sweep in the background, at most once per DECK_ARCHIVE_EVERY seconds."""
    t = time.time()
    if os.environ.get("DECK_NO_AUTO_ARCHIVE") or t - _LAST[0] < knob("DECK_ARCHIVE_EVERY", 60):
        return  # before the config read: a throttled call costs no file read
    if store.config().get("auto_archive", True) is False or not _RUNNING.acquire(blocking=False):
        return
    _LAST[0] = t

    def go():
        try:
            sweep()
        except Exception as e:  # noqa: BLE001 a sweep never breaks a hook
            errlog.note("archive", e)
        finally:
            _RUNNING.release()
    threading.Thread(target=go, daemon=True).start()


def loop() -> None:
    """The live link's clock: a quiet machine still archives what has finished."""
    while True:
        time.sleep(knob("DECK_ARCHIVE_EVERY", 60) + 1)
        soon()
