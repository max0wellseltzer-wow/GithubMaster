"""deck safe: is it safe to close everything and shut the PC down? One answer in plain words, and a checkpoint.

What can be lost by closing now, and how each is checked (read-only, nothing is stopped or killed):
  a string running            queue items "running" and run locks still held (DECK_HOME/locks)
  a Claude session mid-turn   the live link saw it in the last BUSY_S seconds (its turn is likely not over)
  git writing in a repo       .git/index.lock in deck, brain, forge or GithubMaster
  Deck writing a file         a fresh *.tmp next to the state (every write is temp file + rename, so a cut write
                              leaves the old file, but waiting a second costs nothing)
Not a reason to wait: the state and the live link's RAM are on disk (the link saves every second and loads it at its
next start), changes waiting for GitHub stay in pending.jsonl until deck sync, uncommitted work stays in its folder.

When it is safe, DECK_HOME/checkpoint.json records where things stood; the first session after the restart is told
(lace/selfcheck.py), once. `deck safe --wait` checks every few seconds and says (and shows a notification, where
deck/fix/notify.py is present) when it turns safe.
"""
import glob
import json
import os
import time

from deck.base import core, store
from deck.run import runner

BUSY_S = 90


def _locks(now: float) -> list:
    out = []
    for p in glob.glob(os.path.join(glob.escape(store.home()), "locks", "*.lock")):
        info = store._read_json(p, None) or {}
        if float(info.get("until") or 0) > now and runner.lock_held(info):
            out.append(os.path.basename(p)[:-5])
    return sorted(out)


def _sessions(now: float) -> tuple:
    """(busy, note): sessions the live link heard from in the last BUSY_S s; note when the link cannot be asked."""
    from deck.sessions import live
    try:
        got = live.call("state", wait_ms=800)
    except (OSError, RuntimeError, ValueError, KeyError):
        return [], "the live link is not running, so Deck cannot see whether a Claude session is mid-turn: look at your Claude windows"
    ses = ((got.get("state") or {}).get("sessions") or {})
    busy = sorted(f"{k[:8]}" + (f" in {v['cwd']}" if v.get("cwd") else "") for k, v in ses.items()
                  if v.get("state", "live") == "live" and now - float(v.get("seen") or 0) < BUSY_S)
    return busy, ""


def _writing(now: float) -> list:
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(store.home()), "*.tmp"))
                  if now - os.path.getmtime(p) < 10)


def check(link: bool = True) -> dict:
    """{"safe": bool, "wait": [what to wait for], "fine": [what is saved and why it is fine]}."""
    now = time.time()
    s = core.state()
    wait, fine = [], []
    from deck.run import runner
    for q in s["queue"]:
        if q["status"] == "running" and not runner.gone(q):
            wait.append(f"string {q['string']} is running (queue {q['id']}): let it finish, or stop it in the Deck window")
    for n in _locks(now):
        wait.append(f"a run holds the lock {n}: a string is still working")
    if link:
        busy, note = _sessions(now)
        for b in busy:
            wait.append(f"Claude session {b} was working in the last {BUSY_S // 60 or 1} min: let its turn end")
        if note:
            fine.append(note)
    from deck.fix import selfcheck
    for name, lock, age in selfcheck.lock_ages():
        wait.append(f"git is working in {name} ({lock}, {age / 60:.0f} min old; if no git runs, it is left over: delete it)")
    for t in _writing(now):
        wait.append(f"Deck is writing {t}")
    queued = [q["id"] for q in s["queue"] if q["status"] in ("waiting", "approved")]
    if queued:
        fine.append(f"{len(queued)} queued string(s) wait on disk and run after the restart: {', '.join(queued[:5])}")
    pend = store.pending()
    if pend:
        fine.append(f"{len(pend)} change(s) for GitHub are saved on disk; deck sync sends them after the restart")
    for t in core.actives(s):
        h = (t.get("handoff") or {}).get("t") or ""
        last = max((x["t"] for x in s["log"] if f" {t['id']}" in f" {x.get('text', '')}"), default="")
        if last and last > h:
            fine.append(f"{t['id']} ({t['title']}) has work since its last handoff: its session can run deck handoff first")
    fine.append("the state and the live link's memory are saved on disk and load by themselves at the next start")
    if runner.is_agent() and link:
        fine.append("run from a Claude session: that session counts itself as working")
    blind = link and any("cannot see" in f for f in fine)
    return {"safe": not wait, "blind": blind, "wait": wait, "fine": fine}


def _step(t: dict) -> str:
    got = core.next_step(t)
    return f"step {got[0]}: {got[1].get('text', '')}" if got else ""


def checkpoint(s: dict | None = None) -> dict:
    s = s or core.state()
    cp = {"t": store.now(), "resumed": False,
          "active": [{"id": t["id"], "title": t["title"], "project": t["project"],
                      "step": _step(t)}
                     for t in core.actives(s)],
          "queued": [q["id"] for q in s["queue"] if q["status"] in ("waiting", "approved")],
          "pending": len(store.pending())}
    store._write_json(store.path("checkpoint.json"), cp)
    return cp


def resume_note() -> str:
    """Once, at the first session start after a checkpoint: where things stood when the PC was shut down."""
    p = store.path("checkpoint.json")
    cp = store._read_json(p, None)
    if not isinstance(cp, dict) or cp.get("resumed"):
        return ""
    cp["resumed"] = True
    store._write_json(p, cp)
    act = "; ".join(f"{a['id']} {a['title']}" + (f" (next: {a['step']})" if a.get("step") else "") for a in cp.get("active") or [])
    out = f"Deck picked up from the shutdown checkpoint of {cp.get('t', '?')} UTC"
    out += f": active {act}" if act else ": no task was active"
    if cp.get("queued"):
        out += f"; queued strings waiting: {', '.join(cp['queued'][:5])}"
    if cp.get("pending"):
        out += f"; {cp['pending']} change(s) for GitHub: deck sync"
    return out + "."


def text(r: dict) -> str:
    head = ("NOT YET: wait for these, then run deck safe again." if not r["safe"] else
            "SAFE for Deck's own work; it cannot see Claude sessions now, so make sure none is mid-reply." if r.get("blind")
            else "SAFE to shut down.")
    lines = [head] + [f"  wait: {w}" for w in r["wait"]] + [f"  ok:   {f}" for f in r["fine"]]
    return "\n".join(lines)


def _notify(title: str, body: str) -> None:
    try:
        from deck.fix import notify
    except ImportError:
        return  # expected until deck/fix/notify.py is on this Deck: the terminal line is enough
    try:
        notify.send(title, body)
    except Exception as e:  # noqa: BLE001 a toast that fails never fails the check
        from deck.base import errlog
        errlog.note("safe notify", e, quiet=True)


def main(a: list, as_json: bool = False) -> int:
    wait = "--wait" in a
    link = "--no-link" not in a
    every = 5.0
    while True:
        r = check(link)
        if r["safe"] or not wait:
            break
        print(f"{time.strftime('%H:%M:%S')} waiting: " + "; ".join(r["wait"]), flush=True)
        time.sleep(every)
    if r["safe"]:
        r["checkpoint"] = checkpoint()
        if wait:
            _notify("Deck", "Safe to shut down")
    if as_json:
        print(json.dumps(r, indent=1))
    else:
        print(text(r))
    return 0 if r["safe"] else 1
