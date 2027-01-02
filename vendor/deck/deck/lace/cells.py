"""cells: the session as a spreadsheet. A cell is a named read-only command; its value is computed, not remembered.

What it removes: the turn where the model re-runs `pytest -q`, `grep -c TODO`, `git log -1` just to learn a number it
already learned before an edit, and the turns where a handoff carries a stale number as fact. Max names a cell once
(`deck lace cells set tests -- python -m unittest -q`); its value is cached per (repo, cell, tree key) and only cells
whose files changed are recomputed (Build Systems a la Carte, Mokhov, Mitchell, Peyton Jones, ICFP 2018: a build
system recomputes only dirty keys; https://doi.org/10.1145/3236774). Keep the program, not the fact: a handoff or a
summary carries the command, and Deck carries its current value.

Hooks: session start and compaction add one block with the cached values (never run inside the hook); an Edit or
Write starts ONE detached background refresh per repo (lock file with pid), so the values are fresh by the next look;
a prompt adds a line only for a cell whose value changed since this session last saw it. A cell whose command is a
check (common.check_core) is answered from and stored into res_judicata, so the two never disagree.

Escape: `deck lace cells drop NAME` removes a cell; `deck lace cells show` recomputes dirty cells now.
Risk: a cell's command may read things outside the tree (clock, network); its value is then only as fresh as the
last edit. Only a command known to read (common.reads) or a check is taken at `set`, and run later.
"""
import os
import re
import subprocess
import sys
import time

from . import common, path, setting

NAME = "cells"
ABOUT = "named read-only commands whose values Deck keeps current per tree; the session reads them, not re-runs them"
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # holds the deck package
KEEP_TREES = 8


# ---- shared: lock files and detached spawns (reflex uses these too) ----

def _alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":  # os.kill(pid, 0) on Windows sends CTRL_C_EVENT; ask the kernel instead
        try:
            import ctypes
            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(h, ctypes.byref(code))
            k.CloseHandle(h)
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def lock_busy(p: str, max_age: float) -> bool:
    """True while the lock at p is held by a live process younger than max_age seconds."""
    try:
        with open(p, encoding="utf-8") as f:
            pid, t = f.read().split()[:2]
        return _alive(int(pid)) and time.time() - float(t) < max_age
    except OSError:
        return False
    except ValueError:  # nothing in it yet: whoever made it is about to write
        return os.path.exists(p) and time.time() - os.stat(p).st_mtime < 5


def lock_take(p: str, max_age: float) -> bool:
    """Take the lock (pid and time in the file). A dead or too-old holder is cleared once."""
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()} {time.time()}".encode())
            os.close(fd)
            return True
        except FileExistsError:
            if lock_busy(p, max_age):
                return False
            from deck.base import store
            store.drop_old(p, lambda: not lock_busy(p, max_age))
        except OSError:
            return False
    return False


def lock_drop(p: str) -> None:
    try:
        with open(p, encoding="utf-8") as f:
            mine = f.read().split()[:1] == [str(os.getpid())]
        if mine:
            os.remove(p)
    except OSError:
        pass


def spawn(args: list, log: str, cwd: str) -> bool:
    """Start `python -m deck.lace.<...> ARGS` detached; output to log. Returns False when it could not start.
    DECK_DRY_SPAWN=1 (set by `deck lace drill`) writes the would-be command to log and starts nothing: a drill's
    throwaway repo is deleted at once, and a real start there outlived it (27 leftover warm runs on the PC,
    2026-12-09)."""
    if os.environ.get("DECK_DRY_SPAWN") == "1":
        try:
            os.makedirs(os.path.dirname(log), exist_ok=True)
            with open(log, "a", encoding="utf-8") as out:
                out.write("DRY SPAWN (not started): " + " ".join(args) + "\n")
        except OSError:
            pass
        return True
    from deck import own  # -P: this folder is a project, whose json.py or deck/ is not Deck's to load
    env = dict(os.environ)
    env["PYTHONPATH"] = REPO_ROOT + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = 0x08000000 | 0x00000200  # NO_WINDOW (DETACHED would cancel it), NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    try:
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, "a", encoding="utf-8") as out:
            subprocess.Popen(own(*args), cwd=cwd or None, env=env, stdin=subprocess.DEVNULL,
                             stdout=out, stderr=subprocess.STDOUT, **kw)
        return True
    except OSError:
        return False


def run_shell(cmd: str, cwd: str, timeout: float) -> tuple:
    """(exit code, stdout+stderr) of cmd; (None, why) on timeout. The whole process group goes on timeout."""
    kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x00000200}  # NEW_PROCESS_GROUP
    try:
        p = subprocess.Popen(cmd, shell=True, cwd=cwd or None, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", **kw)
    except OSError as e:
        return 127, str(e)
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out or ""
    except subprocess.TimeoutExpired:
        kill_tree(p)
        try:
            p.communicate(timeout=10)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            pass  # a grandchild that outlived the kill still holds the pipe: do not wait on it forever
        return None, f"timed out after {timeout:g} s"


def kill_tree(p) -> None:
    """Kill p and everything it started. On Windows p.kill() ends only cmd.exe (shell=True) and the real command
    lives on, holding the pipe; taskkill /T ends the whole tree."""
    try:
        if os.name != "nt":
            import signal
            os.killpg(p.pid, signal.SIGKILL)
        else:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False)
            p.kill()
    except (OSError, subprocess.SubprocessError):
        pass


# ---- definitions and values ----

def readonly(cmd: str) -> str:
    """'' when cmd only reads (a check, or one that common.reads knows); else why not."""
    return "" if common.check_core(cmd) else common.reads(cmd)


def _did(top: str) -> str:
    return common.digest(top)


def defs(top: str) -> dict:
    d = common.load(os.path.join("cells", "defs.json"), {}).get(top) or {}
    return d if isinstance(d, dict) else {}


def _save_defs(top: str, d: dict) -> None:
    allr = common.load(os.path.join("cells", "defs.json"), {})
    if d:
        allr[top] = d
    else:
        allr.pop(top, None)
    common.save(os.path.join("cells", "defs.json"), allr)


def vals(top: str) -> dict:
    return common.load(os.path.join("cells", f"v_{_did(top)}.json"), {})


def _save_vals(top: str, v: dict) -> None:
    common.save(os.path.join("cells", f"v_{_did(top)}.json"), v)


def summary(cmd: str, rc, text: str) -> str:
    """The value as one short line: a check gives its verdict and count; anything else its last line."""
    core = common.check_core(cmd)
    if rc is None:
        return f"? ({text})"
    if core:
        from . import res_judicata
        v = res_judicata.verdict_of(text, rc != 0)
        if v == "FAIL":
            ln = common.error_line(text)
            return "FAIL" + (f": {ln[:90]}" if ln else f" (exit {rc})")
        m = re.findall(r"\bRan (\d+) tests?\b|\b(\d+) passed\b", text)
        n = next((a or b for a, b in reversed(m)), "")
        return f"{v} {n}".strip()
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    last = lines[-1][:120] if lines else "(no output)"
    more = f" (+{len(lines) - 1} lines)" if len(lines) > 1 else ""
    return (f"exit {rc}: " if rc else "") + last + more


def compute(top: str, name: str, cmd: str, tree: str, timeout: float = 20.0) -> dict:
    """Run one cell on the tree as it is (or take a check's stored result) and keep its value under tree."""
    from . import res_judicata
    wd = common.cwd_of(cmd, top)
    core = common.check_core(cmd)
    r = res_judicata.lookup(wd, core, tree) if core and tree else {}
    if r:
        rc, text = (1 if r.get("verdict") == "FAIL" else 0), r.get("tail", "")
    elif why := readonly(cmd):  # a cell an older Deck took
        rc, text = None, "not run: " + why
    else:
        rc, text = run_shell(cmd, wd, timeout)
        if core and tree and rc is not None and common.tree_key(wd) == tree:
            res_judicata.store(wd, core, tree, res_judicata.verdict_of(text, rc != 0), text, "cells")
    row = {"tree": tree, "value": summary(cmd, rc, text), "rc": rc, "t": time.time(), "cmd": cmd}
    if rc is None or not tree or common.tree_key(top) != tree:
        return row  # timed out or the files moved while it ran: shown, not kept
    v = vals(top)
    c = v.get(name) if isinstance(v.get(name), dict) else {}
    trees = c.get("trees") or {}
    trees[tree] = {"value": row["value"], "t": row["t"], "rc": rc}
    while len(trees) > KEEP_TREES:
        trees.pop(min(trees, key=lambda k: trees[k].get("t", 0)))
    v[name] = {**row, "trees": trees}
    _save_vals(top, v)
    return row


def current(top: str, name: str, cmd: str, tree: str) -> dict:
    """The cached value of a cell for this tree, or {} when dirty."""
    c = vals(top).get(name) or {}
    if c.get("cmd") != cmd:
        return {}
    hit = (c.get("trees") or {}).get(tree)
    return {"tree": tree, **hit} if hit and tree else {}


def refresh(top: str, timeout: float = 20.0, rounds: int = 3) -> int:
    """Recompute every dirty cell of the repo (until the tree holds still, at most `rounds` passes). Returns runs."""
    n = 0
    for _ in range(rounds):
        tree = common.tree_key(top)
        if not tree:
            return n
        dirty = [(k, d["cmd"]) for k, d in defs(top).items() if not current(top, k, d["cmd"], tree)]
        if not dirty:
            return n
        for k, cmd in dirty:
            compute(top, k, cmd, tree, timeout)
            n += 1
        if common.tree_key(top) == tree:
            return n
    return n


def _lock(top: str) -> str:
    return path("cells", f"lock_{_did(top)}.pid")


def _dirty_path(top: str) -> str:
    return os.path.join("cells", f"dirty_{_did(top)}.json")


# ---- the block the hooks show ----

def _cells_now(top: str, tree: str) -> list:
    """[(name, value, label, value digest)] from cached values only."""
    out = []
    v = vals(top)
    dirty_t = common.load(_dirty_path(top), {}).get("t", 0)
    for k, d in defs(top).items():
        c = v.get(k) or {}
        if c.get("cmd") != d.get("cmd") or "value" not in c:
            out.append((k, "not computed yet", "", ""))
            continue
        hit = (c.get("trees") or {}).get(tree) if tree else None
        if hit:
            out.append((k, hit["value"], "same files", common.digest(hit["value"])))
        else:
            since = dirty_t if dirty_t > c.get("t", 0) else c.get("t", 0)
            out.append((k, c["value"], f"stale since {time.strftime('%H:%M', time.localtime(since))}",
                        common.digest(c["value"])))
    return out


def _line(name, value, label) -> str:
    return f"{name}: {value}" + (f" ({label})" if label else "")


def block(cwd: str, sid: str = "", mark: bool = True) -> str:
    top = common.root(cwd)
    if not top or not defs(top):
        return ""
    rows = _cells_now(top, common.tree_key(top))
    if mark and sid:
        common.sess_save(sid, NAME, {"seen": {k: dg for k, _, _, dg in rows}, "top": top})
    return ("DECK cells (computed, not remembered): " + " | ".join(_line(k, v, lb) for k, v, lb, _ in rows)
            + "\n(`deck lace cells show` recomputes stale ones; `deck lace cells drop NAME` removes one)")


# ---- hooks ----

def post_tool(ev):
    if ev.tool not in EDITS:
        return None
    f = str(ev.inp.get("file_path") or ev.inp.get("notebook_path") or "")
    where = os.path.dirname(f) if f and os.path.isabs(f) else ev.cwd
    if not where or not os.path.isdir(where):
        where = ev.cwd
    top = common.root(where)
    if not top or not defs(top):
        return None
    if not common.load(_dirty_path(top), {}).get("t"):
        common.save(_dirty_path(top), {"t": time.time()})
    tmo = float(setting(NAME, "timeout_s", 20))
    if lock_busy(_lock(top), max_age=tmo * (len(defs(top)) + 1) * 3 + 60):
        return None
    spawn(["deck.lace.cells", "refresh", "--repo", top], path("cells", "refresh.log"), top)
    return None


def session_start(ev):
    t = block(ev.cwd, ev.sid)
    return {"context": t} if t else None


def compact(ev):
    t = block(ev.cwd, ev.sid)
    return {"context": "Keep word for word:\n" + t} if t else None


def prompt(ev):
    top = common.root(ev.cwd)
    if not top or not defs(top):
        return None
    seen = common.sess_load(ev.sid, NAME).get("seen") or {}
    rows = _cells_now(top, common.tree_key(top))
    changed = [(k, v, lb) for k, v, lb, dg in rows if dg and seen.get(k) != dg]
    if not changed:
        return None
    common.sess_save(ev.sid, NAME, {"seen": {k: dg for k, _, _, dg in rows}, "top": top})
    return {"context": "\n".join(f"DECK cell changed: {_line(k, v, lb)}" for k, v, lb in changed)
            + "\n(a value Deck computed; `deck lace cells show` for all)"}


# ---- cli ----

def _flag(args: list, name: str, default=""):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            v = args[i + 1]
            del args[i:i + 2]
            return v
    return default


def cli(args: list) -> int:
    args = list(args)
    sub = args.pop(0) if args else "show"
    if sub == "set":
        cmd_parts = []
        if "--" in args:
            i = args.index("--")
            args, cmd_parts = args[:i], args[i + 1:]
            if len(cmd_parts) >= 2 and cmd_parts[-2] == "--repo":
                args += cmd_parts[-2:]
                cmd_parts = cmd_parts[:-2]
        repo = _flag(args, "--repo", os.getcwd())
        if not args or not cmd_parts:
            print("usage: deck lace cells set NAME -- CMD [--repo PATH]")
            return 2
        name, cmd = args[0], " ".join(cmd_parts).strip()
        if not re.fullmatch(r"[\w.-]{1,40}", name):
            print("a cell name is letters, digits, _ . - (40 at most)")
            return 2
        why = readonly(cmd)
        if why:
            print(f"refused: `{cmd}` is not read-only: {why}. A cell may only read.")
            return 1
        top = common.root(repo)
        if not top:
            print(f"refused: {repo} is not in a git repo (a cell's value is kept per tree)")
            return 1
        d = defs(top)
        d[name] = {"cmd": cmd, "t": time.time()}
        _save_defs(top, d)
        print(f"cell {name} = `{cmd}` in {top}")
        return 0
    if sub == "drop":
        repo = _flag(args, "--repo", os.getcwd())
        top = common.root(repo)
        d = defs(top) if top else {}
        if not args or args[0] not in d:
            print("no such cell" + (f": {args[0]}" if args else ""))
            return 1
        d.pop(args[0])
        _save_defs(top, d)
        v = vals(top)
        v.pop(args[0], None)
        _save_vals(top, v)
        print(f"dropped cell {args[0]}")
        return 0
    if sub == "refresh":
        top = common.root(_flag(args, "--repo", os.getcwd()))
        if not top:
            return 1
        tmo = float(setting(NAME, "timeout_s", 20))
        if not lock_take(_lock(top), max_age=tmo * (len(defs(top)) + 1) * 3 + 60):
            return 0
        try:
            n = refresh(top, tmo)
            common.save(_dirty_path(top), {})
        finally:
            lock_drop(_lock(top))
        print(f"{time.strftime('%H:%M:%S')} refreshed {n} cell(s) in {top}")
        return 0
    if sub == "show":
        top = common.root(_flag(args, "--repo", os.getcwd()))
        d = defs(top) if top else {}
        if not d:
            print("no cells in this repo; add one: deck lace cells set NAME -- CMD")
            return 0
        tmo = float(setting(NAME, "timeout_s", 20))
        tree = common.tree_key(top)
        for k, c in d.items():
            hit = current(top, k, c["cmd"], tree)
            row = hit or compute(top, k, c["cmd"], tree, tmo)
            print(f"{k}: {row['value']}  ({'cached' if hit else 'computed now'}; `{c['cmd']}`)")
        return 0
    print("usage: deck lace cells set NAME -- CMD [--repo PATH] | show [--repo PATH] | drop NAME | refresh --repo PATH")
    return 2


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
