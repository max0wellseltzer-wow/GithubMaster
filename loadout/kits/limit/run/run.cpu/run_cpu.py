"""run.cpu: every Claude session on this machine shares its hardware the way programs share a CPU: files, git, cores and memory
have one owner at a time, a queue, and an interrupt line. Says nothing until two things collide.

    hooks: PreToolUse, PostToolBatch, UserPromptSubmit, Notification, Stop, StopFailure, SessionEnd
                                   python -S -B .claude/hooks/run_cpu.py
    ghm cpu                        the sessions on this machine, what each holds, who waits, cores and memory
    ghm cpu map [<ws>]             each part of a CPU, the piece that plays it for Claude, and whether it is on in <ws>
    ghm cpu wait [heavy|<file>]    for a refused session: returns when its turn has come (exit 0; 1 after --max seconds)
    ghm cpu tell <session|all> "<text>"     an interrupt: read after that session's next step, or at its next prompt
    ghm cpu place <words or files> which running session already knows those files, or a fresh one
    ghm cpu halt "<why>" | go      every session's edits and commands refused, until go (the owner's, from a terminal)
    python run_cpu.py --selftest

What is refused, always with who holds it and what to do instead (Deck's slot, heavy lock, tell, place and andon, 2026-12-26,
without its server, its tasks or a hold on a whole session):
    a file       another session, still in its turn, wrote it in the last 10 minutes
    git          a command that moves the tree (checkout, reset, stash, pull...) or sweeps it into a commit (add -A,
                 commit -a) while another session in its turn has fresh edits in the same checkout
    cores        a heavy command while the machine's heavy places are taken (1 under 8 GB or on 4 cores or fewer, else a
                 quarter of the cores; GHM_CPU_HEAVY). Heavy is measured, not guessed: a kind of command that last kept
                 at least half the cores busy for 60 core-seconds, plus the few in HEAVY known to load a PC for minutes
    memory       a heavy command or a new helper while under 8% of memory is free; after 10 minutes it is let through
Everything is one file, cpu.json in GithubMaster's data folder (~/.githubmaster, GHM_DATA): this machine only, no server. A
session that is gone holds nothing. Any fault here lets the call through (hookkit.run). It never reads plan usage.
Cost: no text at all until something collides. One process per matched tool call and one per batch.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FRESH = 600             # seconds an edit keeps its file while its session is still in its turn
GONE = 1800             # a session with no known process counts as gone after this long without a hook
FLOOR = 0.08            # free memory, as a share of all of it, under which heavy work waits
PATIENCE = 600          # and how long it may be made to wait for memory alone
CORE_SECONDS = 60
BACKGROUND = 3600       # the longest a background command keeps its place
TURN = 60               # a place given to the first in line is kept for it this long
# Loaded Max's 4 GB PC for minutes when several ran at once (Deck's heavy list, 2026-12-08); others are learned.
HEAVY = re.compile(r"\bgraphify\s+(?:update|extract|build|\.)|\b(?:plants|evidence|verifyGHM)\.py\b|\bassay\b\S*\s+run\b")
GIT = r"\bgit\b(?:\s+(?:-C\s+(?:\"[^\"]*\"|\S+)|-c\s+\S+|--?[\w-]+(?:=\S+)?))*\s+"
MOVES = re.compile(GIT + r"(?:checkout|switch|reset|rebase|merge|pull|clean|restore|cherry-pick|revert|am|stash(?!\s+(?:list|show)))\b")
SWEEPS = re.compile(GIT + r"(?:add\s+(?:\S+\s+)*?(?:-A|--all|-u|\.)(?=\s|$)|commit\s+(?:\S+\s+)*?(?:-[a-z]*a[a-z]*|--all)(?=\s|$))")
INTO = re.compile(r"(?:^|&&|;)\s*cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)|\bgit\s+-C\s+(\"[^\"]+\"|'[^']+'|\S+)")
QUOTES = re.compile(r"\"[^\"]*\"|'[^']*'")


# ---------- the machine ----------

def memory() -> tuple:
    """(free, all) bytes of memory; (0, 0) where it cannot be read."""
    try:
        if os.name == "nt":
            import ctypes
            raw = (ctypes.c_ulonglong * 8)()                # MEMORYSTATUSEX: two DWORDs, then seven 64-bit counts
            raw[0] = 64
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(raw)):
                return raw[2], raw[1]
        rows = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines() if ":" in line)
        return int(rows["MemAvailable"].split()[0]) * 1024, int(rows["MemTotal"].split()[0]) * 1024
    except (OSError, KeyError, ValueError, AttributeError):
        return 0, 0


def busy() -> float | None:
    """Core-seconds this machine has worked since it started; None where it cannot be read."""
    try:
        if os.name == "nt":
            import ctypes
            idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
            if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in (idle, kernel, user))):
                return None
            return (kernel.value + user.value - idle.value) / 1e7       # kernel time counts the idle time too
        ticks = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
        return (sum(ticks) - ticks[3] - ticks[4]) / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError, AttributeError):
        return None


def running(pid: int) -> bool:
    """Whether a process is there. Never signals one on Windows, where os.kill would end it."""
    if os.name == "nt":
        import ctypes
        api = ctypes.windll.kernel32
        api.OpenProcess.restype = ctypes.c_void_p
        handle = api.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return api.GetLastError() == 5                  # there, and not ours to ask
        code = ctypes.c_ulong()
        api.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
        api.CloseHandle(ctypes.c_void_p(handle))
        return code.value == 259                            # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True


def places() -> int:
    asked = os.environ.get("GHM_CPU_HEAVY", "")
    if asked.isdecimal() and int(asked):
        return int(asked)
    cores, total = os.cpu_count() or 1, memory()[1]
    return 1 if cores <= 4 or 0 < total < 8 << 30 else cores // 4


# ---------- the one state file ----------

def folder() -> Path:
    return Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster")


def look() -> dict:
    try:
        state = json.loads((folder() / "cpu.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    state = state if isinstance(state, dict) else {}
    for name, empty in (("sessions", {}), ("calls", {}), ("heavy", []), ("line", []), ("cost", {}), ("mail", {}), ("halt", "")):
        if type(state.get(name)) is not type(empty):
            state[name] = empty
    return state


@contextmanager
def machine():
    """The state, read, changed by the caller and written back whole, one process at a time. A lock older than 5 s is a
    crashed one's; a lock not had within 2 s raises, and the hook lets the call through."""
    folder().mkdir(parents=True, exist_ok=True)
    lock, end = folder() / "cpu.lock", time.time() + 2
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):          # Windows says PermissionError while a delete is pending
            try:
                if time.time() - lock.stat().st_mtime > 5:
                    lock.unlink()
                    continue
            except OSError:
                pass
            if time.time() > end:
                raise TimeoutError("cpu.lock is held")
            time.sleep(0.01)
    try:
        state = look()
        tidy(state)
        yield state
        fd, name = tempfile.mkstemp(dir=str(folder()), prefix="cpu.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(state, out)
        for left in (4, 3, 2, 1, 0):
            try:
                os.replace(name, folder() / "cpu.json")
                break
            except PermissionError:                         # Windows: someone is reading it this instant
                if not left:
                    os.unlink(name)
                    raise
                time.sleep(0.02)
    finally:
        lock.unlink(missing_ok=True)


def alive(row: dict) -> bool:
    quiet = time.time() - row.get("seen", 0)
    if row.get("cwd") and not os.path.isdir(row["cwd"]):    # its folder was deleted: a test's session, or a removed worktree
        return False
    return running(row["pid"]) and quiet < 86400 if row.get("pid") else quiet < GONE


def tidy(state: dict) -> None:
    now = time.time()
    state["sessions"] = {sid: row for sid, row in state["sessions"].items() if alive(row)}
    live = state["sessions"]
    state["heavy"] = [h for h in state["heavy"] if h["sid"] in live and h["until"] > now]
    state["line"] = [w for w in state["line"] if w["sid"] in live and now - w["seen"] < TURN]
    state["mail"] = {sid: said for sid, said in state["mail"].items() if sid in live}
    state["calls"] = {use: call for use, call in state["calls"].items() if call["sid"] in live and now - call["t"] < BACKGROUND}
    state["cost"] = dict(list(state["cost"].items())[-300:])


# ---------- what a call would touch ----------

def commands(line: str) -> list:
    return [part.strip() for part in re.split(r"&&|\|\||[;\n]", line) if part.strip() and not re.match(r"\s*cd\s", part)]


def kinds(part: str) -> str:
    """`python3 -B a/x.py --all` is `python3 x.py`, `npm run build` is `npm run build`: what a cost is remembered under."""
    words = [w for w in part.split() if not re.match(r"\w+=", w)]
    plain = [w.strip("\"'").replace("\\", "/").rsplit("/", 1)[-1] for w in words if not w.startswith("-")]
    return " ".join(plain[:2 if plain[:1] and re.match(r"python|node|bash|sh$|pwsh", plain[0]) else 3])[:80]


def weight(state: dict, line: str) -> str:
    """Why this command is heavy, or ''."""
    for part in commands(line):
        if HEAVY.search(QUOTES.sub("''", part)):
            return "is known to load a PC for minutes"
        cost = state["cost"].get(kinds(part), 0)
        if cost >= CORE_SECONDS:
            return f"used {cost:.0f} core-seconds here last time"
    return ""


def full(path: str, cwd: str) -> str:
    return os.path.normcase(os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))).replace("\\", "/")


def checkout(path: str) -> str:
    """The checkout a folder is in, read off the disk (a worktree's .git is a file), or ''."""
    at = Path(path)
    return next((str(p).replace("\\", "/") for p in (at, *at.parents) if (p / ".git").exists()), "")


def session_line(state: dict, sid: str) -> str:
    row = state["sessions"].get(sid, {})
    return f"session {sid[:8]} (in {row.get('cwd', '?')})"


def others(state: dict, sid: str) -> list:
    """(session, file, seconds ago) of each fresh edit of another session that is still in its turn."""
    now = time.time()
    return [(other, path, now - at) for other, row in state["sessions"].items() if other != sid and row.get("state") == "running"
            for path, at in row.get("files", {}).items() if now - at < FRESH]


def refusal(state: dict, sid: str, tool: str, ask: dict, cwd: str) -> str:
    """Why this call must wait, or ''. Taking a heavy place and joining the line happen here too."""
    if state["halt"]:
        return f"the owner has stopped every session on this machine: {state['halt']}. Say so and end your turn."
    line = kit.code_of(str(ask.get("command") or "")) if tool in kit.SHELL_TOOLS else ""
    if line and all(re.search(r"\brun_cpu\.py\b|\bghm\s+cpu\b", part) for part in commands(line)):
        return ""
    fresh = others(state, sid)
    if fresh:
        mine = {full(p, cwd) for p in kit.writes(tool, ask)[:20] if not p.startswith("(")}
        for other, path, ago in fresh:
            if path in mine:
                return (f"{session_line(state, other)} edited {path} {ago:.0f} s ago and is still at work. Do another part first, or "
                        f"wait for its turn to end: {ME} wait \"{path}\"")
        bare = QUOTES.sub(lambda m: m.group(0) if m.group(0)[1:2] in "/.~" or m.group(0)[2:3] == ":" else "''", line)
        moves, sweeps = MOVES.search(bare), SWEEPS.search(bare)
        if moves or sweeps:
            went = [next(filter(None, m.groups())).strip("\"'") for m in INTO.finditer(line)]
            top = checkout(full(went[-1] if went else ".", cwd))
            hit = [(o, p) for o, p, _ in fresh if top and p.startswith(os.path.normcase(top).replace("\\", "/") + "/")]
            if hit:
                files = ", ".join(p[len(top) + 1:] for _, p in hit[:4]) + (f" and {len(hit) - 4} more" if len(hit) > 4 else "")
                what = "would change files under it" if moves else "would commit its half-done edits as yours: add your own files by name"
                return (f"{session_line(state, hit[0][0])} is editing this checkout now ({files}), and `{(moves or sweeps).group(0).strip()}` "
                        f"{what}. Or wait for its turn to end: {ME} wait \"{hit[0][1]}\"")
    why = "starts a helper" if tool in ("Agent", "Task") else weight(state, line) if line else ""
    if not why:
        return ""
    free, total = memory()
    row = state["sessions"][sid]
    if total and free < FLOOR * total:
        since = row.setdefault("short", time.time())
        if time.time() - since < PATIENCE:
            return (f"this machine has {free >> 20} MB of memory free of {total >> 20}, and this {why}. Go on with light work and try "
                    f"again later; it is let through after {PATIENCE // 60} minutes whatever the memory.")
    else:
        row.pop("short", None)
    if not line:
        return ""
    held, line_up = state["heavy"], [w["sid"] for w in state["line"]]
    before = line_up.index(sid) if sid in line_up else len(line_up)
    if before >= places() - len(held):
        first = (held or state["line"])[0]
        said = f"runs `{first['cmd']}`, {(time.time() - first['t']) / 60:.0f} min so far" if held else "is next in line"
        return (f"heavy work takes turns on this machine, and this {why}. {session_line(state, first['sid'])} {said}. Do light work, or "
                f"take your place in line, then send this again: {ME} wait heavy")
    limit = ask.get("timeout") if isinstance(ask.get("timeout"), (int, float)) else 120000
    state["heavy"].append({"sid": sid, "use": "", "cmd": line.strip()[:80], "t": time.time(), "bg": bool(ask.get("run_in_background")),
                           "until": time.time() + (BACKGROUND if ask.get("run_in_background") else limit / 1000 + 60)})
    state["line"] = [w for w in state["line"] if w["sid"] != sid]
    return ""


# ---------- the hooks ----------

ME = ("python " if os.name == "nt" else "python3 ") + f'"{Path(__file__).resolve().as_posix()}"'


def learn(state: dict, done: list) -> None:
    """What a command cost, from the machine's own counters: only when it was the one call of its batch, ran alone among
    the sessions and kept half the cores busy, so a long sleep or somebody else's work is not taken for its own."""
    call, now = state["calls"].get(done[0]) if len(done) == 1 else None, busy()
    if not call or now is None or call.get("busy") is None or call["bg"] or len(state["calls"]) > 1:
        return
    parts = commands(call["cmd"])
    took, used = time.time() - call["t"], now - call["busy"]
    if len(parts) == 1 and took > 0:
        cost = used if used >= CORE_SECONDS and used >= took * (os.cpu_count() or 1) / 2 else 0
        state["cost"].pop(kinds(parts[0]), None)
        if cost:
            state["cost"][kinds(parts[0])] = round(cost)


def context_size(ev: dict) -> int:
    """Tokens the session's last request carried, from the tail of its transcript."""
    try:
        with open(ev["transcript_path"], "rb") as rows:
            rows.seek(max(0, os.path.getsize(ev["transcript_path"]) - 200000))
            found = re.findall(rb'"usage":\{[^{}]*', rows.read())
        return sum(int(n) for n in re.findall(rb'"(?:input_tokens|cache_read_input_tokens|cache_creation_input_tokens)":(\d+)', found[-1]))
    except (OSError, KeyError, IndexError, TypeError):
        return 0


def reply(ev: dict) -> dict | None:
    name, sid, cwd = (str(ev.get(k) or "") for k in ("hook_event_name", "session_id", "cwd"))
    if not sid or not name:
        return None
    with machine() as state:
        if name == "SessionEnd":
            state["sessions"].pop(sid, None)
            return None
        row = state["sessions"].setdefault(sid, {"files": {}})
        pid = os.environ.get("CLAUDE_PID", "")
        row.update(seen=time.time(), cwd=cwd or row.get("cwd", ""), pid=int(pid) if pid.isdecimal() else 0)
        if name == "Notification":                          # waiting for a person: said by `ghm cpu`, frees nothing
            row["waits"] = str(ev.get("message") or "")[:120]
            return None
        row.pop("waits", None)
        tool, use = str(ev.get("tool_name") or ""), str(ev.get("tool_use_id") or "")
        ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
        if name == "PreToolUse":
            row["state"] = "running"
            why = refusal(state, sid, tool, ask, cwd)
            if why:
                return kit.deny(f"[run.cpu] {why}")
            for path in kit.writes(tool, ask)[:20]:
                if not path.startswith("("):
                    row["files"].pop(full(path, cwd), None)
                    row["files"][full(path, cwd)] = time.time()
            row["files"] = dict(list(row["files"].items())[-60:])
            if tool in kit.SHELL_TOOLS:
                state["calls"][use] = {"sid": sid, "t": time.time(), "busy": busy(), "bg": bool(ask.get("run_in_background")),
                                       "cmd": kit.code_of(str(ask.get("command") or ""))[:300]}
                for held in state["heavy"]:
                    if held["sid"] == sid and not held["use"]:
                        held["use"] = use
            return None
        if name == "PostToolBatch":
            calls = ev.get("tool_calls") if isinstance(ev.get("tool_calls"), list) else []
            done = [str(c.get("tool_use_id") or c.get("id") or "") for c in calls if isinstance(c, dict)]
            learn(state, [use for use in done if use in state["calls"]])
        else:                                               # a prompt or an end of turn: no call of it is still running
            done = [use for use, call in state["calls"].items() if call["sid"] == sid]
            row["state"] = "running" if name == "UserPromptSubmit" else "idle"
            row["context"] = context_size(ev) or row.get("context", 0) if name == "Stop" else row.get("context", 0)
        quiet = name == "Stop" and ev.get("background_tasks") == []
        for use in done:
            state["calls"].pop(use, None)
        state["heavy"] = [h for h in state["heavy"] if h["sid"] != sid or (h["bg"] and not quiet) or
                          (name == "PostToolBatch" and h["use"] not in done)]
        if name == "StopFailure" or not state["mail"].get(sid):
            return None
        said = "[run.cpu] " + "\n".join(state["mail"].pop(sid))
    return kit.block(said) if name == "Stop" else kit.context(name, said)


# ---------- the commands ----------

MAP = (     # part of a CPU, what it is for a Claude session, the piece that plays it (a path under loadout/)
    ("scheduler, bus lock", "files and git shared by sessions", "kits/limit/run/run.cpu"),
    ("cores, thermal limit", "heavy commands, memory, helpers", "kits/limit/run/run.cpu"),
    ("interrupts, halt", "tell a running session, stop them all", "kits/limit/run/run.cpu"),
    ("boot", "settings, environment and rules of a workspace", "presets"),
    ("registers", "the few lines a session starts with", "kits/remember/keel/keel.os"),
    ("main memory", "the context window and its compaction", "kits/remember/compact/compact.window"),
    ("disk", "memory kept between sessions", "kits/remember/memory/memory.base"),
    ("L1 cache", "the prompt cache", "kits/limit/cache/cache.freeze"),
    ("load unit", "searches and file reads", "kits/find/reads/reads.search"),
    ("store unit", "edits, and the one copy of each thing", "guards/dupes/dupes.graph"),
    ("output bus", "long command output", "kits/shrink/trim/trim.pointer"),
    ("instruction set", "which tools a session has", "kits/limit/tools/tools.core"),
    ("microcode", "skills", "kits/limit/skills/skills.shelf"),
    ("I/O ports", "MCP servers and connectors", "kits/limit/tools/tools.mcpgate"),
    ("worker cores", "helper agents", "kits/limit/subagents/subagents.base"),
    ("clock speed", "model and effort for a job", "kits/limit/situations/situations.router"),
    ("protection rings", "permissions", "kits/limit/deny/deny.base"),
    ("watchdog", "going in circles, failing the same way", "guards/loop/loop.cycle"),
    ("trap", "a stop that is not done yet", "checks/gate/gate.base"),
    ("counters", "what sessions spent (ghm usage)", "usageGHM.py"),
    ("front panel", "the status line", "kits/watch/meter/meter.glance"),
    ("timer", "runs with nobody there (ghm away)", "awayGHM.py"),
    ("other machines", "cloud sessions (ghm fleet)", "cloudGHM.py"),
)


def cpu_map(ws: str) -> int:
    here = next((p for p in HERE.parents if p.name == "loadout"), None)
    if not here:
        print("REFUSED: the map reads GithubMaster's own pieces: run it as ghm cpu map")
        return 1
    wired = " ".join(row["command"] for row in kit.hooks_in_force(ws))
    for part, what, piece in MAP:
        at = here / piece
        scripts = [p.name for p in at.glob("*.py") if p.name != "install.py"] if re.search(r"\.\w+$", piece) and at.is_dir() else []
        on = "command" if piece.endswith(".py") else "settings" if not scripts else "on" if any(s in wired for s in scripts) else "off"
        print(f"{part:<21} {on:<8} {what:<48} {piece.rsplit('/', 1)[-1]}")
    return 0


def top() -> int:
    state = look()
    tidy(state)
    free, total = memory()
    print(f"machine: {os.cpu_count()} cores, {free >> 20} of {total >> 20} MB free, heavy places {len(state['heavy'])}/{places()} taken"
          + (f", HALTED: {state['halt']}" if state["halt"] else ""))
    for sid, row in sorted(state["sessions"].items(), key=lambda pair: -pair[1].get("seen", 0)):
        fresh = [p for p, at in row.get("files", {}).items() if time.time() - at < FRESH and row.get("state") == "running"]
        held = [h["cmd"] for h in state["heavy"] if h["sid"] == sid]
        print(f"  {sid[:8]}  {'waits' if row.get('waits') else row.get('state', '?'):<8} {row.get('context', 0) // 1000:>4}k  {row.get('cwd', '')}"
              + "".join(f"\n            {note}" for note in ([f"waits for you: {row['waits']}"] if row.get("waits") else [])
                        + [f"heavy: {cmd}" for cmd in held] + [f"editing: {p}" for p in fresh[:5]]))
    for at, waiting in enumerate(state["line"], 1):
        print(f"  in line {at}: {waiting['sid'][:8]}")
    print(f"{len(state['sessions'])} sessions here")
    return 0


def wait(what: str, sid: str, most: float) -> int:
    end, path = time.time() + most, full(what, os.getcwd())
    while True:
        if what == "heavy":
            with machine() as state:
                mine = next((w for w in state["line"] if w["sid"] == sid), None)
                if not mine:
                    mine = {"sid": sid, "t": time.time()}
                    state["line"].append(mine)
                mine["seen"] = time.time()
                free = state["line"].index(mine) < places() - len(state["heavy"])
        else:
            free = not any(p == path for _, p, _ in others(look(), sid))
        if free:
            print("your turn: send it again now" + (f", within {TURN} s" if what == "heavy" else ""))
            return 0
        if time.time() >= end:
            print("still taken: do other work and ask again")
            return 1
        time.sleep(1)


def place(words: list) -> int:
    state = look()
    tidy(state)
    asked = {w.lower() for text in words for w in re.findall(r"\w{3,}", text)}
    best = []
    for sid, row in state["sessions"].items():
        hit = [p for p in row.get("files", {}) if asked & {w.lower() for w in re.findall(r"\w{3,}", p.rsplit("/", 1)[-1].rsplit(".", 1)[0])}]
        if hit:
            best.append((len(hit), -row.get("context", 0), sid, hit))
    if not best:
        print("no running session knows these files: start a fresh one")
        return 0
    count, _, sid, hit = max(best)
    print(f"{session_line(state, sid)} edited {count} of them: {', '.join(hit[:4])}")
    print(f'next: ghm cpu tell {sid[:8]} "<the job>"')
    return 0


def main(argv: list) -> int:
    word, rest = (argv[0], argv[1:]) if argv else ("", [])
    sid, model = os.environ.get("CLAUDE_CODE_SESSION_ID", ""), bool(os.environ.get("CLAUDECODE"))
    if word == "map" and len(rest) < 2:
        return cpu_map(rest[0] if rest else os.getcwd())
    if word == "wait":
        most = float(rest[rest.index("--max") + 1]) if "--max" in rest[:-1] and rest[rest.index("--max") + 1].isdecimal() else 90
        what = [w for w in rest if w != "--max" and w != f"{most:.0f}"] or ["heavy"]
        if what == ["heavy"] and sid not in look()["sessions"]:
            print("REFUSED: only a session this machine knows can stand in line")
            return 1
        return wait(what[0], sid, most)
    if word == "place" and rest:
        return place(rest)
    if word == "tell" and len(rest) == 2 and rest[1].strip():
        with machine() as state:
            to = [s for s in state["sessions"] if s != sid and (rest[0] == "all" or s.startswith(rest[0]))]
            if not to or (rest[0] != "all" and len(to) > 1):
                print(f"REFUSED: {len(to)} sessions here answer to {rest[0]!r}; ghm cpu lists them")
                return 1
            who = f"From session {sid[:8]}, another Claude, not the owner:" if model else "From the owner, typed in a terminal:"
            for one in to:
                state["mail"].setdefault(one, []).append(f"{who} {rest[1][:2000]}")
        print(f"told {len(to)}: read after the next step, or at the next prompt")
        return 0
    if word in ("halt", "go") and len(rest) == (word == "halt"):
        if model:
            print(f"REFUSED: {word} is the owner's, typed in a terminal")
            return 1
        with machine() as state:
            state["halt"] = rest[0] if rest else ""
        print("halted: every session's edits and commands are refused until: ghm cpu go" if rest else "going again")
        return 0
    if word == "top" and not rest:
        return top()
    print("usage: ghm cpu [top | map [<ws>] | wait [heavy|<file>] [--max S] | tell <session|all> \"<text>\" | place <words> | halt \"<why>\" | go]")
    return 2


# ---------- the proof ----------

def selftest() -> int:
    import contextlib
    import io
    global memory, busy
    bad, real, kept = [], (memory, busy), dict(os.environ)
    repo = kit.sandbox()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        os.environ.update(GHM_DATA=data, GHM_CPU_HEAVY="1")
        for gone in ("CLAUDE_PID", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(gone, None)
        gauge = {"free": 4 << 30, "busy": 0.0}
        memory, busy = lambda: (gauge["free"], 8 << 30), lambda: gauge["busy"]

        def fire(sid, name, tool="", use="u", **ask):
            ev = {"hook_event_name": name, "session_id": sid, "cwd": str(repo), "tool_name": tool, "tool_input": ask, "tool_use_id": use}
            got = reply({**ev, "tool_calls": [{"tool_use_id": use}], "background_tasks": []})
            return json.dumps(got) if got else ""

        def typed(*argv):
            with contextlib.redirect_stdout(io.StringIO()) as said:
                code = main(list(argv))
            return code, said.getvalue()

        def want(label, got, piece):                        # piece "": silence is wanted
            if (piece not in got) if piece else got:
                bad.append(f"{label}: got {got[:160]!r}")

        def age(change):
            with machine() as state:
                change(state)

        edit = lambda sid, path="a.py": fire(sid, "PreToolUse", "Edit", file_path=str(repo / path))       # noqa: E731
        shell = lambda sid, line, use="s", **more: fire(sid, "PreToolUse", "Bash", use, command=line, **more)   # noqa: E731
        want("the first editor", edit("aaaa"), "")
        want("the same file, another session", edit("bbbb"), "session aaaa")
        want("another file", edit("bbbb", "b.py"), "")
        want("a shell write to it", shell("bbbb", "echo x > a.py"), "session aaaa")
        want("a branch change under it", shell("bbbb", "git checkout main"), "git checkout")
        want("a sweep of it into a commit", shell("bbbb", "git add -A && git commit -m x"), "half-done")
        want("commit -am", shell("bbbb", "git commit -am x"), "half-done")
        for line in ("git add b.py", "git commit -m 'git add -A'", "git stash list", "git status", "git log -a", "grep -rn 'git reset' .",
                     f"cd {data} && git checkout main"):
            want(line, shell("bbbb", line), "")
        want("waiting while it is held", str(typed("wait", str(repo / "a.py"), "--max", "0")[0]), "1")
        fire("aaaa", "Stop")
        want("after the holder's turn", edit("bbbb"), "")
        want("waiting once it is free", str(typed("wait", str(repo / "b2.py"))[0]), "0")
        age(lambda s: s["sessions"]["bbbb"]["files"].update({k: 0 for k in s["sessions"]["bbbb"]["files"]}))
        want("an old edit", edit("aaaa"), "")
        fire("bbbb", "Stop")
        # cores: a cost is learned from the machine's counters, then takes turns
        want("a command nobody has timed", shell("aaaa", "make all", "m1"), "")
        gauge["busy"] += 5000.0
        age(lambda s: s["calls"]["m1"].update(t=time.time() - 100))
        fire("aaaa", "PostToolBatch", use="m1")
        want("a heavy one, places free", shell("aaaa", "cd x && make all", "m2"), "")
        want("a second heavy one", shell("bbbb", "make all"), "takes turns")
        want("light work beside it", shell("bbbb", "ls -la"), "")
        want("heavy words in quotes", shell("bbbb", "echo 'graphify update'"), "")
        want("a known heavy one", shell("bbbb", "graphify update ."), "takes turns")
        os.environ["CLAUDE_CODE_SESSION_ID"] = "bbbb"
        want("in line, still taken", str(typed("wait", "heavy", "--max", "0")[0]), "1")
        fire("aaaa", "PostToolBatch", use="m2")
        want("jumping the line", shell("aaaa", "make all", "m3"), "next in line")
        want("the first in line", str(typed("wait", "heavy")[0]), "0")
        want("its turn", shell("bbbb", "make all", "m4"), "")
        os.environ.pop("CLAUDE_CODE_SESSION_ID")
        fire("bbbb", "PostToolBatch", use="m4")
        want("a background one", shell("aaaa", "make all", "m5", run_in_background=True), "")
        fire("aaaa", "PostToolBatch", use="m5")
        want("while it runs in the background", shell("bbbb", "make all"), "takes turns")
        fire("aaaa", "Stop")                                # nothing left in the background
        want("once it ended", shell("bbbb", "make all", "m6"), "")
        fire("bbbb", "SessionEnd")
        want("a holder that is gone", shell("aaaa", "make all", "m7"), "")
        fire("aaaa", "PostToolBatch", use="m7")
        shell("aaaa", "sleep 99", "z1")
        age(lambda s: s["calls"]["z1"].update(t=time.time() - 99))
        fire("aaaa", "PostToolBatch", use="z1")
        want("a long sleep is not heavy", str("sleep 99" in look()["cost"]), "False")
        # memory
        gauge["free"] = 100 << 20
        age(lambda s: s["cost"].update({"make all": 5000}))
        want("heavy with no memory", shell("aaaa", "make all", "m8"), "100 MB")
        want("a helper with no memory", fire("aaaa", "PreToolUse", "Agent", prompt="x"), "100 MB")
        want("light with no memory", shell("aaaa", "ls"), "")
        age(lambda s: s["sessions"]["aaaa"].update(short=time.time() - PATIENCE - 1))
        want("not for ever", fire("aaaa", "PreToolUse", "Agent", prompt="x"), "")
        gauge["free"] = 4 << 30
        # interrupts, halt, place
        fire("cccc", "UserPromptSubmit")
        want("tell", typed("tell", "aa", "look at b.py")[1], "told 1")
        want("read mid-turn", fire("aaaa", "PostToolBatch", use="q"), "From the owner, typed in a terminal: look at b.py")
        want("read once", fire("aaaa", "PostToolBatch", use="q"), "")
        os.environ.update(CLAUDECODE="1", CLAUDE_CODE_SESSION_ID="cccc")
        want("a session is not the owner", typed("tell", "all", "hello")[1], "told 1")
        want("and says so", fire("aaaa", "Stop"), "not the owner")
        want("a session cannot halt", typed("halt", "x")[1], "REFUSED")
        for gone in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(gone)
        typed("halt", "wrong branch")
        want("halted", edit("cccc", "z.py"), "wrong branch")
        typed("go")
        want("going", edit("cccc", "zebra.py"), "")
        want("place", typed("place", "fix the zebra")[1], "cccc")
        want("place, nobody", typed("place", "giraffe")[1], "fresh one")
        want("the table", typed("top")[1], "editing: ")
        # a dead process, a torn file, a stale lock and a held one
        dead = kit.subprocess.Popen([sys.executable, "-c", ""])
        dead.wait()
        age(lambda s: s["sessions"]["cccc"].update(pid=dead.pid))
        want("a session whose folder is gone", str(alive({"seen": time.time(), "cwd": str(repo / "gone")})), "False")
        want("a crashed session holds nothing", edit("aaaa", "zebra.py"), "")
        (Path(data) / "cpu.json").write_text("{torn", encoding="utf-8")
        want("a torn state", edit("aaaa"), "")
        (Path(data) / "cpu.lock").write_text("", encoding="utf-8")
        os.utime(Path(data) / "cpu.lock", (1, 1))
        want("a crashed lock", edit("aaaa"), "")
        memory, busy = real
        free, total = memory()
        if sys.platform in ("linux", "win32"):
            bad += ["the memory of this machine was not read"] * (not 0 < free <= total)
            bad += ["the work of this machine was not read"] * (not busy())
        bad += ["this process is not seen running"] * (not running(os.getpid()))
        loadout = next((p for p in HERE.parents if p.name == "loadout"), None)
        if loadout:
            bad += [f"the map names {piece}, which is not there" for _, _, piece in MAP if not (loadout / piece).exists()]
            want("the map", typed("map", str(repo))[1], "scheduler, bus lock   off")
    os.environ.clear()
    os.environ.update(kept)
    return kit.report("RUN.CPU", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 1 or sys.stdin is None or sys.stdin.isatty():
        sys.exit(main(sys.argv[1:] or ["top"]))
    kit.run(reply)
