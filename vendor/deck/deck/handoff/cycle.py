"""Rebirth of Max's own sessions, done by Deck itself: no command, no /clear, no typing.

At the end of a turn (the Stop hook: nothing is in flight), when the ski-rental rule says a session's context costs
more to carry than a fresh start, Deck:
  1. sends the session back once to write its handoff (Done / Left / Next / Watch): it alone knows where it stands,
     and it costs one short reply. Saved in DECK_HOME/handoffs/SID.md, on the task, and on every card of it,
  2. at the Stop after that, writes the card (DECK_HOME/fresh/) and opens the successor in the same folder, where
     the old one ran: the desktop app's Code tab (claude://code/new, the opener prefilled: Max presses Enter) or a
     terminal running claude (starts by itself, same model and effort). Its SessionStart gets the card,
  3. archives the old session (`deck archive restore SID` brings it back; typing in it again does too) and, in a
     terminal only, closes its claude process. An app session's window is left to Max: closing it would kill the app.
The same happens from the Deck window's "rebirth" button. Desktop only: a cloud session has no window to open.
Turn it off with config auto_cycle: false; skip the handoff turn with config handoff_ask: false.
"""
import os
import subprocess
import sys
import threading
import time

from deck.base import errlog


def _parents_posix(pid: int) -> list:
    out = []
    for _ in range(12):
        if pid <= 1:
            break
        try:
            with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
                st = f.read()
            name, ppid = st[st.index("(") + 1:st.rindex(")")], int(st[st.rindex(")") + 2:].split()[1])
        except (OSError, ValueError):
            try:
                r = subprocess.run(["ps", "-o", "ppid=,comm=", "-p", str(pid)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=3)
                ppid_s, _, name = r.stdout.strip().partition(" ")
                ppid = int(ppid_s)
            except (OSError, ValueError, subprocess.SubprocessError):
                break
        out.append((pid, os.path.basename(name.strip())))
        pid = ppid
    return out


def _parents_windows(pid: int) -> list:
    ps = ("Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId) $($_.ParentProcessId) $($_.Name)\" }")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return []
    table = {}
    for ln in r.stdout.splitlines():
        bits = ln.split(" ", 2)
        if len(bits) == 3 and bits[0].isdigit() and bits[1].isdigit():
            table[int(bits[0])] = (int(bits[1]), bits[2])
    out = []
    for _ in range(12):
        if pid not in table:
            break
        ppid, name = table[pid]
        out.append((pid, name))
        pid = ppid
    return out


def find(start: int, entry: str = "") -> tuple:
    """(pid, app): the Claude Code process above a hook (the nearest ancestor named claude), and whether it runs
    inside the Claude desktop app (another claude above it, or CLAUDE_CODE_ENTRYPOINT says desktop)."""
    chain = _parents_windows(start) if os.name == "nt" else _parents_posix(start)
    mine = [i for i, (_, name) in enumerate(chain) if "claude" in name.lower()]
    if not mine:  # never a bare node/IDE host: closing the wrong process is worse than not closing one
        return 0, "desktop" in entry.lower()
    app = "desktop" in entry.lower() or (len(mine) > 1 and "cli" not in entry.lower())
    return chain[mine[0]][0], app


def claude_pid(start: int) -> int:
    return find(start)[0]


def still_claude(pid: int) -> bool:
    """The pid is still a claude process (pids are reused): checked right before it is closed."""
    if os.name == "nt":
        try:
            r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=10)
            return "claude" in r.stdout.lower()
        except (OSError, subprocess.SubprocessError):
            return False
    chain = _parents_posix(pid)
    return bool(chain) and chain[0][0] == pid and "claude" in chain[0][1].lower()


def _kill(pid: int) -> None:
    if os.environ.get("DECK_NO_KILL"):
        return
    if not still_claude(pid):
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=10)
    else:
        import signal
        os.kill(pid, signal.SIGTERM)


HANDOFF_ASK = ("Deck: this session's context now costs more to carry than a fresh start. Deck opens the next "
               "session after this reply and archives this one. Reply with ONLY the handoff, at most 10 short lines, "
               "starting with the word HANDOFF:\nHANDOFF\nDone: what is finished (commits, PRs, files)\n"
               "Left: what is not, and why\nNext: the very first action for the next session\n"
               "Watch: a trap or open question (optional)\nDo no other work in this reply.")


def handoff_of(said: str) -> str:
    """The handoff in the session's reply: from the line HANDOFF on (else the whole reply), within the card's room."""
    from deck.handoff import card
    text = said or ""
    at = text.find("HANDOFF")
    if at >= 0:
        text = text[at + len("HANDOFF"):].lstrip(" :*#\n")
    return text.strip()[:card.HANDOFF_CAP]


def rebirth(sid: str, cwd: str, model: str = "", effort: str = "", pid: int = 0, last: str = "",
            handoff: str = "", app: bool = False) -> str:
    """Open the fresh session from the card, archive the old one. Returns what happened, in one line."""
    from deck.handoff import card, fresh, route
    from deck.base import core
    from deck.sessions import dials, live
    s = core.state()
    if handoff:
        card.save_handoff(sid, handoff)
        from deck.handoff import enforce  # the task's handoff, else handoff-REPO: both shared and archived for good
        enforce.keep(sid, handoff, cwd)
        s = core.state()
    text = card.build(s, sid, "" if handoff else last, cwd, wait=live.LOCAL is None)
    hand = route.value(sid, "handoff", "card")
    if hand in ("card+files", "full"):  # a bigger handoff: the files the task changed, then the last words
        try:
            files = subprocess.run(["git", "status", "--porcelain"], cwd=cwd or None, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace",
                                   timeout=5).stdout.splitlines()[:30]
        except (OSError, subprocess.SubprocessError):
            files = []
        if files:
            text += "\nFILES CHANGED: " + ", ".join(f[3:] for f in files)
        if hand == "full" and last:
            text += "\nLAST WORDS: " + last[-3000:]
    if route.value(sid, "rebirth_model") == "step_down" and model in dials.options("model"):
        model = dials.step("model", model, -1)  # the old context is gone: no cache to lose by stepping down
    where = where_to(app)
    md, run = fresh.save(sid, text, cwd, model, effort, inline=route.value(sid, "opener") == "inline_card")
    try:  # the successor's first start in this folder takes this card (deck/sessions/live.py born)
        live.hook_call("reborn_wait", sid, cwd=cwd)
    except Exception as e:  # noqa: BLE001 the opener still points at the card file
        errlog.note("rebirth wait", e, quiet=True)
    opened = fresh.launch_app(md, cwd) if where == "app" else fresh.launch(run)
    if not opened.startswith("a fresh session is opening"):
        return f"rebirth of {sid[:8]} not done: {opened}"
    try:
        live.hook_call("retire", "", to=sid, swap="rebirth")
    except Exception as e:  # noqa: BLE001 the window is open; the hold is bookkeeping
        errlog.note("rebirth hold", e, quiet=True)
    why = f"reborn: {'its own handoff' if handoff else 'its card'} went to a fresh session in the {where}"
    from deck.fix import notify
    notify.send("Deck: session reborn", f"{sid[:8]} goes on from its {'handoff' if handoff else 'card'} in the {where}")
    if sid in core.state()["sessions"]:  # a session Deck never joined (no task) has no board row to archive
        core.change("session_archive", sid=sid, why=why)
    try:
        live.hook_call("archived", sid, why=why)
    except Exception as e:  # noqa: BLE001
        errlog.note("rebirth archive", e, quiet=True)
    if pid and where == "terminal" and not app:
        time.sleep(float(os.environ.get("DECK_CYCLE_GRACE", "3")))  # let the old turn's hooks finish writing
        try:
            _kill(pid)
        except (OSError, subprocess.SubprocessError) as e:
            return f"reborn; the old window ({pid}) could not be closed: {e}"
    return (f"{sid[:8]} reborn from its {'handoff' if handoff else 'card'} in the {where}; archived"
            + ("; the old window closed" if pid and where == "terminal" and not app else ""))


def where_to(app: bool) -> str:
    """config reborn_in: auto (where the old one ran), app or terminal."""
    from deck.base import store
    pick = str(store.config().get("reborn_in") or "auto")
    return pick if pick in ("app", "terminal") else ("app" if app else "terminal")


def later(*a, **kw) -> None:
    def go():
        try:
            sys.stderr.write(rebirth(*a, **kw) + "\n")
        except Exception as e:  # noqa: BLE001 never takes the live link down
            errlog.note("rebirth", e)
    threading.Thread(target=go, daemon=True).start()
