"""One heavy job at a time on this PC, across every session, hook and script (Max, 2026-12-08).

Found 2026-12-08: graphify rebuilds started by several sessions' hooks piled up on Max's 4 GB PC, and each session
went on starting more work, not knowing what the others ran. Deck holds the one machine-wide lock "heavy-job"
(DECK_HOME/locks/heavy-job.lock, the lock `deck sys run` already takes for a heavy action) and makes everyone use it:

  a session's Bash/PowerShell call   the pre-tool hook matches it against the heavy patterns. Free: the session
                                     takes the lock for the call (released at PostToolUse; a background call keeps
                                     it until `deck heavy release` or the session ends). Taken: the call is refused,
                                     naming the holder, its command and how long it has held it.
  a hook, git hook or script         `deck heavy run [--name N] [--wait S] [--timeout S] -- CMD...` takes the lock
                                     (waits up to S seconds, else exits 4 without running), runs CMD, and on
                                     timeout stops its whole process tree (workers too), then releases.
  anything that only asks            `deck heavy check` exits 0 when free, 1 when taken (prints the holder).

A lock is dead when its time ran out, or its holder was a process (`deck heavy run`) that is gone.
Patterns: DEFAULTS plus config "heavy" (deck heavy add REGEX); "heavy_off" lists defaults to drop (Max).
Off: config "heavy_guard": false.
"""
import json
import os
import re
import signal
import subprocess
import time

from deck.base import store
from deck.run import runner

LOCK = "heavy-job"
BG_HOLD = 7200            # seconds a background call's claim lasts unless released (Bash's longest background run)
FG_DEFAULT = 120          # Bash's default timeout, seconds
# Commands known to load this PC for minutes (regex, searched in the command). Each one named by evidence:
DEFAULTS = (
    r"\bgraphify\s+(update|extract|build|\.)",   # graph rebuilds. Not graph_fresh.py: it takes this lock itself
                                                  # (GithubMaster PR 290); claimed here too, its rebuild would wait
                                                  # on the very call that runs it
    r"\bplants\.py\b", r"\bevidence\.py\b",       # assay: "one heavy job at a time" (assay/CLAUDE.md)
    r"\bassay\b\S*\s+run\b",                      # assay run (same rule)
    r"\bbench[/\\]learn\b|\bbench\.learn\b",      # deck's learn bench (several claude -p sessions)
)


def on() -> bool:
    return store.config().get("heavy_guard", True) is not False


def patterns() -> list:
    cfg = store.config()
    off = set(cfg.get("heavy_off") or [])
    return [p for p in DEFAULTS if p not in off] + [p for p in cfg.get("heavy") or [] if p not in DEFAULTS]


def match(cmd: str) -> str:
    """The pattern that makes this command heavy, or ''."""
    for p in patterns():
        try:
            if re.search(p, cmd or ""):
                return p
        except re.error:
            continue
    return ""


def _path() -> str:
    return runner._lock_path(LOCK)


def alive(pid: int) -> bool:
    """Whether a process is running. Never signals it (os.kill on Windows would end it)."""
    if not pid:
        return False
    if os.name == "nt":
        try:
            p = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=10, creationflags=0x08000000)  # CREATE_NO_WINDOW: the Deck window asks too
        except (OSError, subprocess.TimeoutExpired):
            return True
        return str(pid) in p.stdout
    try:  # Linux: a zombie (ended, not yet reaped by its parent) is not running
        with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
            if f.read().rsplit(")", 1)[-1].split()[0] == "Z":
                return False
    except (OSError, IndexError):
        pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:
        return True


def _look(p: str) -> tuple:
    """(who holds the lock file p or {}, whether it is a dead one's)."""
    info = store._read_json(p, None) if os.path.isfile(p) else None
    if not os.path.isfile(p):
        return {}, False
    if not isinstance(info, dict):
        try:  # half-written: the writer is between create and write; count it held for a moment
            if time.time() - os.path.getmtime(p) < 5:
                return {"run": "starting", "until": time.time() + 5}, False
        except OSError:
            return {}, False
        return {}, True
    if float(info.get("until") or 0) < time.time() or (info.get("proc") and not alive(int(info.get("pid") or 0))):
        return {}, True
    return info, False


def holder() -> dict:
    """Who holds the lock now ({} when nobody). A dead lock is removed on the way."""
    p = _path()
    info, dead = _look(p)
    if dead:
        store.drop_old(p, lambda: _look(p)[1])
    return info


def _take(info: dict) -> bool:
    holder()  # clears a dead one
    try:
        fd = os.open(_path(), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(info, f)
    return True


def _drop(info_match) -> bool:
    h = holder()
    return bool(h and info_match(h)) and runner.unlock(_path())


def describe(h: dict) -> str:
    held = time.time() - float(h.get("t") or time.time())
    who = h.get("sid") and f"session {str(h['sid'])[:8]}" or h.get("run") or "?"
    left = max(0, float(h.get("until") or 0) - time.time())
    return (f"{who} runs {str(h.get('cmd') or h.get('run') or '?')[:120]!r} "
            f"(held {held / 60:.0f} min; lock ends by itself in {left / 60:.0f} min)")


# ---------------- sessions: the pre-tool and post-tool hooks ----------------

def claim(sid: str, tool: str, inp: dict) -> str:
    """Pre-tool: '' to go ahead (the lock is taken if the command is heavy), else the refusal."""
    if tool not in ("Bash", "PowerShell") or not on():
        return ""
    cmd = str(inp.get("command") or "")
    pat = match(cmd)
    if not pat or re.match(r"\s*(deck|python3?\s+(-\S+\s+)*-m\s+deck)\s+heavy\b", cmd):
        return ""
    bg = bool(inp.get("run_in_background"))
    try:
        secs = float(inp.get("timeout") or FG_DEFAULT * 1000) / 1000
    except (TypeError, ValueError):
        secs = FG_DEFAULT
    now = time.time()
    mine = {"sid": sid, "run": f"session {sid[:8]}: {cmd[:80]}", "cmd": cmd[:300], "pattern": pat, "bg": bg, "t": now, "pid": 0,
            "until": now + (BG_HOLD if bg else secs + 60)}
    h = holder()
    if h and h.get("sid") == sid and not h.get("bg"):
        _drop(lambda x: x.get("sid") == sid)   # its own foreground claim whose post-tool never came
        h = {}
    if not h and _take(mine):
        return ""
    h = holder() or {"run": "another job"}
    return (f"deck: one heavy job at a time on this PC, and {describe(h)}. This command matches the heavy pattern "
            f"{pat!r}. Do other work and run it later (`deck heavy` shows when it is free; "
            f"`deck heavy run --wait 600 -- CMD` waits for it). Do not run it another way.")


def done(sid: str) -> None:
    """Post-tool (or the call failed): the session's foreground claim ends with its call."""
    _drop(lambda h: h.get("sid") == sid and not h.get("bg"))


def ended(sid: str) -> None:
    """The session ended: every claim of it ends, a background one too."""
    _drop(lambda h: h.get("sid") == sid)


# ---------------- scripts and hooks: deck heavy run ----------------

def _stop_tree(p: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=30)
    else:
        try:
            os.killpg(p.pid, signal.SIGKILL)   # noqa: W07 POSIX branch; Windows uses taskkill /T above
        except (ProcessLookupError, PermissionError):
            p.kill()
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def run(cmd: list, name: str = "", wait: float = 0, timeout: float = 3600, echo=print) -> int:
    """Run cmd holding the lock. 4: the lock stayed taken for `wait` seconds (cmd did not run). 124: timed out."""
    if not cmd:
        echo("deck heavy run: give the command after --")
        return 2
    label = name or " ".join(cmd)[:120]
    end = time.time() + max(0.0, wait)
    while True:
        info = {"run": label, "cmd": " ".join(cmd)[:300], "pid": os.getpid(), "proc": True, "t": time.time(),
                "until": time.time() + timeout + 60}
        if _take(info):
            break
        if time.time() >= end:
            h = holder()
            echo(f"deck heavy: not run, {describe(h) if h else 'the lock was taken'}")
            return 4
        time.sleep(1.0)
    kw = {"creationflags": 0x00000200} if os.name == "nt" else {"start_new_session": True}
    try:
        p = subprocess.Popen(cmd, **kw)
        try:
            return p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _stop_tree(p)
            echo(f"deck heavy: {label} ran past {timeout:.0f} s; it and every process it started were stopped")
            return 124
    except OSError as e:
        echo(f"deck heavy: could not start {cmd[0]}: {e}")
        return 127
    finally:
        _drop(lambda h: h.get("proc") and int(h.get("pid") or 0) == os.getpid())
