"""run.cpu: every Claude session on this machine shares its hardware the way programs share a CPU: files, git, cores and memory
have one owner at a time, a queue, and an interrupt line. Says nothing until two things collide.

    hooks: PreToolUse, PostToolBatch, UserPromptSubmit, Notification, SubagentStop, Stop, StopFailure, SessionEnd
                                   python -S -B .claude/hooks/run_cpu.py
    ghm cpu                        the sessions on this machine, what each holds, who waits, cores and memory
    ghm cpu score                  its own grade: what it refused, how often that was right, what it costs, whether it earns its place
    ghm cpu map [<ws>]             each part of a CPU, the piece that plays it for Claude, and whether it is on in <ws>
    ghm cpu wait [cores|<thing>|<file>]   for a refused session: returns when its turn has come (exit 0; 1 after --max seconds)
    ghm cpu tell <session|all> "<text>"     an interrupt: read after that session's next step, or at its next prompt
    ghm cpu place <words or files> which running session already knows those files, or a fresh one
    ghm cpu halt "<why>" | go      every session's edits and commands refused, until go (the owner's, from a terminal)
    python run_cpu.py --selftest

What is refused, always with who holds it and what to do instead (Deck's slot, heavy lock, tell, place and andon, 2026-12-26,
without its server, its tasks or a hold on a whole session):
    a file       another session, still in its turn, or another helper of this one, still at work, wrote it a short while ago
    git          a command that moves the tree (checkout, reset, stash, pull...) or sweeps it into a commit (add -A,
                 commit -a) while another session in its turn has fresh edits in the same checkout
    cores        a heavy command while the machine's heavy places are taken (1 under 8 GB or on 4 cores or fewer, else a
                 quarter of the cores; GHM_CPU_HEAVY). Heavy is measured, not guessed: a kind of command that last kept
                 at least half the cores busy for 60 core-seconds, plus the few in HEAVY known to load a PC for minutes
    any thing    one at a time, whatever a workspace's config/cpu.txt names: `port 3000: npm run dev|vite` is a name, then
                 the commands that need it. The name is shared by every workspace of the machine; `cores: <commands>`
                 adds to the heavy ones
    memory       a heavy command or a new helper while under 8% of memory is free; after 10 minutes it is let through
It learns from this machine alone. How long a file stays its editor's: 1.5 times the wait that 95 of 100 second edits of a
file in one turn came within (2 to 30 minutes; 10 until 40 were seen), halved while most refusals prove needless. How long a
job has left: from its last run. A refusal over a file or git was right when the holder then did change what was held.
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

FRESH = 600             # seconds an edit keeps its file while its editor is still at work, until window() has learned better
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
    for name, empty in (("sessions", {}), ("calls", {}), ("held", []), ("line", []), ("cost", {}), ("took", {}),
                        ("mail", {}), ("halt", ""), ("gaps", []), ("open", []), ("score", {})):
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
    state["held"] = [h for h in state["held"] if h["sid"] in live and h["until"] > now]
    state["line"] = [w for w in state["line"] if w["sid"] in live and now - w["seen"] < TURN]
    state["mail"] = {sid: said for sid, said in state["mail"].items() if sid in live}
    state["calls"] = {use: call for use, call in state["calls"].items() if call["sid"] in live and now - call["t"] < BACKGROUND}
    for name in ("cost", "took"):
        state[name] = dict(list(state[name].items())[-300:])
    grade(state, lambda o: False if o["sid"] not in live or now - o["t"] > BACKGROUND else None)


def grade(state: dict, verdict) -> None:
    """Settle the refusals still open: verdict(one) is True (the holder did change it again), False (it did not) or None."""
    left = []
    for one in state["open"]:
        said = verdict(one)
        if said is None:
            left.append(one)
        else:
            tally(state, one["kind"], "right" if said else "needless")
    state["open"] = left


def tally(state: dict, kind: str, what: str) -> None:
    row = state["score"].setdefault("kinds", {}).setdefault(kind, {})
    row[what] = row.get(what, 0) + 1


def window(state: dict) -> float:
    """Seconds an edit keeps its file, learned here (the docstring says how)."""
    gaps, kinds_of = sorted(state["gaps"]), state["score"].get("kinds", {}).values()
    right, needless = (sum(k.get(w, 0) for k in kinds_of) for w in ("right", "needless"))
    learned = 1.5 * gaps[int(len(gaps) * 0.95)] if len(gaps) >= 40 else FRESH
    return min(1800, max(120, learned / (2 if right + needless >= 20 and needless > right else 1)))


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


def rules(cwd: str) -> tuple:
    """([(thing, commands that need it)], [lines that cannot be read]) of the workspace's config/cpu.txt."""
    try:
        rows = Path(checkout(cwd) or cwd, "config", "cpu.txt").read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return [], []
    good, bad = [], []
    for row in rows:
        name, _, need = (part.strip() for part in row.partition(":"))
        if not row.strip() or row.lstrip().startswith("#"):
            continue
        try:
            good += [(name.lower(), re.compile(need))] if name and need else []
            bad += [] if name and need else [row]
        except re.error:
            bad.append(row)
    return good, bad


def needs(state: dict, line: str, cwd: str) -> dict:
    """{thing: why} of the things this command must have to itself; `cores` has several places."""
    out, bare = {}, [QUOTES.sub("''", part) for part in commands(line)]
    for name, need in rules(cwd)[0]:
        if any(need.search(part) for part in bare):
            out[name] = "is named heavy in config/cpu.txt" if name == "cores" else f"needs {name}"
    heavy = weight(state, line)
    return {**out, "cores": heavy} if heavy else out


def full(path: str, cwd: str) -> str:
    return os.path.normcase(os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))).replace("\\", "/")


def checkout(path: str) -> str:
    """The checkout a folder is in, read off the disk (a worktree's .git is a file), or ''."""
    at = Path(path)
    return next((str(p).replace("\\", "/") for p in (at, *at.parents) if (p / ".git").exists()), "")


def session_line(state: dict, sid: str, asker: str = "") -> str:
    if sid == asker:
        return "another helper or command of this same session"
    row = state["sessions"].get(sid, {})
    return f"session {sid[:8]} (in {row.get('cwd', '?')})"


def others(state: dict, sid: str, agent: str = "") -> list:
    """(session, file, seconds ago) of each fresh edit by someone still at work: another session in its turn, a helper of
    one, or another helper of this one. What the main session edited is not held from the helper it then sends."""
    now, keep = time.time(), window(state)
    return [(other, path, now - at) for other, row in state["sessions"].items() for path, (at, by) in row.get("files", {}).items()
            if now - at < keep and (by in row.get("helpers", []) and (other, by) != (sid, agent) if by
                                    else other != sid and row.get("state") == "running")]


def left_of(state: dict, held: dict) -> str:
    """How far along a job is, with what its last run took."""
    ran = time.time() - held["t"]
    last = max((state["took"].get(kinds(part), 0) for part in commands(held["cmd"])), default=0)
    return f"{ran / 60:.0f} min so far" + (f", about {(last - ran) / 60:.0f} more by its last run" if last - ran > 30 else "")


def refusal(state: dict, sid: str, agent: str, tool: str, ask: dict, cwd: str) -> str:
    """Why this call must wait, or ''. What it needs is taken here too, all of it or nothing."""
    def held_by(kind: str, other: str, files: list) -> None:
        tally(state, kind, "refused")
        one = {"kind": kind, "sid": other, "files": files[:20], "for": sid}
        if one not in [{k: o[k] for k in one} for o in state["open"]]:
            state["open"].append({**one, "t": time.time()})

    if state["halt"]:
        return f"the owner has stopped every session on this machine: {state['halt']}. Say so and end your turn."
    line = kit.code_of(str(ask.get("command") or "")) if tool in kit.SHELL_TOOLS else ""
    if line and all(re.search(r"\brun_cpu\.py\b|\bghm\s+cpu\b", part) for part in commands(line)):
        return ""
    fresh = others(state, sid, agent)
    if fresh:
        mine = {full(p, cwd) for p in kit.writes(tool, ask)[:20] if not p.startswith("(")}
        for other, path, ago in fresh:
            if path in mine:
                held_by("file", other, [path])
                return (f"{session_line(state, other, sid)} edited {path} {ago:.0f} s ago and is still at work. Do another part first, or "
                        f"wait for it to finish: {ME} wait \"{path}\"")
        bare = QUOTES.sub(lambda m: m.group(0) if m.group(0)[1:2] in "/.~" or m.group(0)[2:3] == ":" else "''", line)
        moves, sweeps = MOVES.search(bare), SWEEPS.search(bare)
        if moves or sweeps:
            went = [next(filter(None, m.groups())).strip("\"'") for m in INTO.finditer(line)]
            top = checkout(full(went[-1] if went else ".", cwd))
            hit = [(o, p) for o, p, _ in fresh if top and p.startswith(os.path.normcase(top).replace("\\", "/") + "/")]
            if hit:
                held_by("git", hit[0][0], [p for o, p in hit if o == hit[0][0]])
                files = ", ".join(p[len(top) + 1:] for _, p in hit[:4]) + (f" and {len(hit) - 4} more" if len(hit) > 4 else "")
                what = "would change files under it" if moves else "would commit its half-done edits as yours: add your own files by name"
                return (f"{session_line(state, hit[0][0], sid)} is editing this checkout now ({files}), and `{(moves or sweeps).group(0).strip()}` "
                        f"{what}. Or wait for its turn to end: {ME} wait \"{hit[0][1]}\"")
    wanted = {"cores": "starts a helper"} if tool in ("Agent", "Task") else needs(state, line, cwd) if line else {}
    if not wanted:
        return ""
    why = wanted.get("cores")
    free, total = memory()
    row = state["sessions"][sid]
    if why and total and free < FLOOR * total:
        since = row.setdefault("short", time.time())
        if time.time() - since < PATIENCE:
            tally(state, "memory", "refused")
            return (f"this machine has {free >> 20} MB of memory free of {total >> 20}, and this {why}. Go on with light work and try "
                    f"again later; it is let through after {PATIENCE // 60} minutes whatever the memory.")
    else:
        row.pop("short", None)
    if not line:
        return ""
    for thing, why in wanted.items():
        held, waiting = ([h for h in state[name] if h["what"] == thing] for name in ("held", "line"))
        line_up, room = [w["sid"] for w in waiting], (places() if thing == "cores" else 1) - len(held)
        if (line_up.index(sid) if sid in line_up else len(line_up)) >= room:
            tally(state, thing, "refused")
            first = (held or waiting)[0]
            said = f"runs `{first['cmd']}`, {left_of(state, first)}" if held else "is next in line"
            return (f"{'heavy work' if thing == 'cores' else thing} is used in turns on this machine, and this {why}. "
                    f"{session_line(state, first['sid'], sid)} {said}. Do other work, or take your place in line, then send this "
                    f"again: {ME} wait \"{thing}\"")
    limit, bg = ask.get("timeout") if isinstance(ask.get("timeout"), (int, float)) else 120000, bool(ask.get("run_in_background"))
    state["held"] += [{"what": thing, "sid": sid, "agent": agent, "use": "", "cmd": line.strip()[:80], "t": time.time(), "bg": bg,
                       "until": time.time() + (BACKGROUND if bg else limit / 1000 + 60)} for thing in wanted]
    state["line"] = [w for w in state["line"] if w["sid"] != sid or w["what"] not in wanted]
    return ""


# ---------- the hooks ----------

ME = ("python " if os.name == "nt" else "python3 ") + f'"{Path(__file__).resolve().as_posix()}"'


def learn(state: dict, done: list) -> None:
    """What a command took and cost, from the machine's own counters: only when it was the one call of its batch. Its cost
    only when it also ran alone among the sessions and kept half the cores busy, so a long sleep or somebody else's work is
    not taken for its own."""
    call, now = state["calls"].get(done[0]) if len(done) == 1 else None, busy()
    parts = commands(call["cmd"]) if call and not call["bg"] else []
    if len(parts) != 1:
        return
    kind, took = kinds(parts[0]), time.time() - call["t"]
    state["took"].pop(kind, None)
    if took >= 20:
        state["took"][kind] = round(took)
    if now is None or call.get("busy") is None or len(state["calls"]) > 1:
        return
    used = now - call["busy"]
    state["cost"].pop(kind, None)
    if used >= CORE_SECONDS and used >= took * (os.cpu_count() or 1) / 2:
        state["cost"][kind] = round(used)


def note_edits(state: dict, sid: str, agent: str, paths: list) -> None:
    """The files a call writes, now this editor's; a second edit in one turn teaches window(), and settles a refusal."""
    row, now = state["sessions"][sid], time.time()
    for path in paths:
        at, by = row["files"].pop(path, (0, ""))
        if by == agent and at > row.get("turn", now):
            state["gaps"] = [*state["gaps"], round(now - at, 1)][-300:]
        row["files"][path] = (now, agent)
        grade(state, lambda o: True if o["sid"] == sid and path in o["files"] else None)      # noqa: B023
    row["files"] = dict(list(row["files"].items())[-60:])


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
    name, sid, cwd, agent = (str(ev.get(k) or "") for k in ("hook_event_name", "session_id", "cwd", "agent_id"))
    if not sid or not name:
        return None
    with machine() as state:
        if name == "SessionEnd":
            state["sessions"].pop(sid, None)
            return None
        row = state["sessions"].setdefault(sid, {"files": {}, "helpers": [], "turn": time.time()})
        score = state["score"]
        score.update(since=score.get("since", time.time()), hooks=score.get("hooks", 0) + 1,
                     cpu=round(score.get("cpu", 0) + time.process_time(), 3))
        pid = os.environ.get("CLAUDE_PID", "")
        row.update(seen=time.time(), cwd=cwd or row.get("cwd", ""), pid=int(pid) if pid.isdecimal() else 0)
        if name == "Notification":                          # waiting for a person: said by `ghm cpu`, frees nothing
            row["waits"] = str(ev.get("message") or "")[:120]
            return None
        row.pop("waits", None)
        tool, use = str(ev.get("tool_name") or ""), str(ev.get("tool_use_id") or "")
        ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
        if name == "PreToolUse":
            if agent and agent not in row["helpers"]:
                row["helpers"] = [*row["helpers"], agent][-50:]
            elif not agent:
                row["state"] = "running"
            score["most"] = max(score.get("most", 0), sum(r.get("state") == "running" for r in state["sessions"].values()))
            why = refusal(state, sid, agent, tool, ask, cwd)
            if why:
                return kit.deny(f"[run.cpu] {why}")
            note_edits(state, sid, agent, [full(p, cwd) for p in kit.writes(tool, ask)[:20] if not p.startswith("(")])
            if tool in kit.SHELL_TOOLS:
                state["calls"][use] = {"sid": sid, "agent": agent, "t": time.time(), "busy": busy(), "bg": bool(ask.get("run_in_background")),
                                       "cmd": kit.code_of(str(ask.get("command") or ""))[:300]}
                for held in state["held"]:
                    if held["sid"] == sid and held["agent"] == agent and not held["use"]:
                        held["use"] = use
            return None
        if name == "PostToolBatch":
            calls = ev.get("tool_calls") if isinstance(ev.get("tool_calls"), list) else []
            done = [str(c.get("tool_use_id") or c.get("id") or "") for c in calls if isinstance(c, dict)]
            learn(state, [use for use in done if use in state["calls"]])
        else:                                               # a prompt or an end of turn: no call of its own is still running
            done = [use for use, call in state["calls"].items() if call["sid"] == sid and call["agent"] == agent]
            if name == "SubagentStop":
                row["helpers"] = [a for a in row["helpers"] if a != agent]
            elif name == "UserPromptSubmit":
                row.update(state="running", turn=time.time())
            else:
                row.update(state="idle", context=context_size(ev) or row.get("context", 0))
            if name != "UserPromptSubmit":                  # what it held and did not touch again was refused for nothing
                mine = {path for path, (_, by) in row["files"].items() if by == agent}
                grade(state, lambda o: False if o["sid"] == sid and mine & set(o["files"]) else None)
        quiet = name == "Stop" and ev.get("background_tasks") == []
        for use in done:
            state["calls"].pop(use, None)
        state["held"] = [h for h in state["held"] if h["sid"] != sid or (h["bg"] and not quiet) or
                         (h["use"] not in done if name == "PostToolBatch" else h["agent"] != agent)]
        if name in ("StopFailure", "SubagentStop") or agent or not state["mail"].get(sid):
            return None
        said = "[run.cpu] " + "\n".join(state["mail"].pop(sid))
    return kit.block(said) if name == "Stop" else kit.context(name, said)


# ---------- the commands ----------

MAP = (     # part of a CPU, what it is for a Claude session, the piece that plays it (a path under loadout/)
    ("scheduler, bus lock", "files and git shared by sessions", "kits/limit/run/run.cpu"),
    ("cores, ports, devices", "heavy commands, memory, config/cpu.txt", "kits/limit/run/run.cpu"),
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
    ("threads", "helper agents (their files: run.cpu)", "kits/limit/subagents/subagents.base"),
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
    print(f"machine: {os.cpu_count()} cores, {free >> 20} of {total >> 20} MB free, heavy places {sum(h['what'] == 'cores' for h in state['held'])}/{places()} taken"
          + (f", HALTED: {state['halt']}" if state["halt"] else ""))
    good, bad = rules(os.getcwd())
    print("".join(f"rule: {name}: {need.pattern}\n" for name, need in good) + "".join(f"rule that cannot be read: {b}\n" for b in bad), end="")
    for sid, row in sorted(state["sessions"].items(), key=lambda pair: -pair[1].get("seen", 0)):
        fresh = [p for o, p, _ in others(state, "") if o == sid]
        held = [f"{h['what']}: {h['cmd']}, {left_of(state, h)}" for h in state["held"] if h["sid"] == sid]
        print(f"  {sid[:8]}  {'waits' if row.get('waits') else row.get('state', '?'):<8} {row.get('context', 0) // 1000:>4}k  {row.get('cwd', '')}"
              + "".join(f"\n            {note}" for note in ([f"waits for you: {row['waits']}"] if row.get("waits") else [])
                        + [f"{len(row['helpers'])} helpers at work"] * bool(row.get("helpers")) + held + [f"editing: {p}" for p in fresh[:5]]))
    for at, waiting in enumerate(state["line"], 1):
        print(f"  in line {at}: {waiting['sid'][:8]} for {waiting['what']}")
    print(f"{len(state['sessions'])} sessions here")
    return 0


def score() -> int:
    """Its own grade, from what it saw here. Changes nothing."""
    state = look()
    said, days = state["score"], max(0, time.time() - state["score"].get("since", time.time())) / 86400
    counts = said.get("kinds", {})
    print(f"{days:.1f} days, {said.get('hooks', 0)} hooks, {1000 * said.get('cpu', 0) / max(1, said.get('hooks', 0)):.0f} ms of processor "
          f"each, {said.get('most', 0)} sessions at work at once at most")
    for kind, row in sorted(counts.items()):
        graded = f", right {row.get('right', 0)}, needless {row.get('needless', 0)}" if kind in ("file", "git") else ""
        print(f"  {kind:<12} refused {row.get('refused', 0)}{graded}")
    print(f"an edit keeps its file {window(state) / 60:.0f} min ({'learned from ' + str(len(state['gaps'])) + ' second edits' if len(state['gaps']) >= 40 else 'not learned yet'}); "
          f"{len(state['cost'])} heavy commands learned")
    right, needless, refused = (sum(row.get(w, 0) for row in counts.values()) for w in ("right", "needless", "refused"))
    if days < 7:
        print("TOO EARLY: ask again after a week of use")
    elif not refused:
        print("IDLE: nothing collided here; without several sessions at once it earns nothing, so take it out")
    elif needless > right:
        print("TOO CAUTIOUS: most graded refusals were needless; it has halved how long an edit keeps its file"
              if right + needless >= 20 else "TOO FEW TO SAY: under 20 graded refusals")
    else:
        print(f"EARNS ITS PLACE: {refused} collisions stopped")
    return 0


def wait(what: str, sid: str, most: float) -> int:
    end, path = time.time() + most, full(what, os.getcwd())
    thing = what.lower() if what.lower() in ("cores", *(name for name, _ in rules(os.getcwd())[0]), *(h["what"] for h in look()["held"])) else ""
    while True:
        if thing:
            with machine() as state:
                mine = next((w for w in state["line"] if w["sid"] == sid and w["what"] == thing), None)
                if not mine:
                    mine = {"sid": sid, "what": thing, "t": time.time()}
                    state["line"].append(mine)
                mine["seen"] = time.time()
                ahead = [w for w in state["line"] if w["what"] == thing].index(mine)
                free = ahead < (places() if thing == "cores" else 1) - sum(h["what"] == thing for h in state["held"])
        else:
            free = not any(p == path for _, p, _ in others(look(), sid))
        if free:
            print("your turn: send it again now" + (f", within {TURN} s" if thing else ""))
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
        what = [w for w in rest if w != "--max" and w != f"{most:.0f}"] or ["cores"]
        if sid not in look()["sessions"]:
            print("REFUSED: only a session this machine knows can wait")
            return 1
        return wait(" ".join(what), sid, most)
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
    if word == "score" and not rest:
        return score()
    if word == "top" and not rest:
        return top()
    print("usage: ghm cpu [top | score | map [<ws>] | wait [cores|<thing>|<file>] [--max S] | tell <session|all> \"<text>\" | place <words> | halt \"<why>\" | go]")
    return 2


# ---------- the proof ----------

def selftest() -> int:
    import contextlib
    import io
    global memory, busy
    bad, real, kept = [], (memory, busy), dict(os.environ)
    repo, kept_dir = kit.sandbox(), os.getcwd()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        os.environ.update(GHM_DATA=data, GHM_CPU_HEAVY="1")
        for gone in ("CLAUDE_PID", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(gone, None)
        gauge = {"free": 4 << 30, "busy": 0.0}
        memory, busy = lambda: (gauge["free"], 8 << 30), lambda: gauge["busy"]

        def fire(sid, name, tool="", use="u", agent="", **ask):
            ev = {"hook_event_name": name, "agent_id": agent, "session_id": sid, "cwd": str(repo), "tool_name": tool, "tool_input": ask, "tool_use_id": use}
            got = reply({**ev, "tool_calls": [{"tool_use_id": use}], "background_tasks": []})
            return json.dumps(got) if got else ""

        def typed(*argv):
            with contextlib.redirect_stdout(io.StringIO()) as said:
                code = main(list(argv))
            return code, said.getvalue()

        def waits(sid, what):
            os.environ["CLAUDE_CODE_SESSION_ID"] = sid
            code = typed("wait", what, "--max", "0")[0]
            os.environ.pop("CLAUDE_CODE_SESSION_ID")
            return code

        def want(label, got, piece):                        # piece "": silence is wanted
            if (piece not in got) if piece else got:
                bad.append(f"{label}: got {got[:160]!r}")

        def age(change):
            with machine() as state:
                change(state)

        edit = lambda sid, path="a.py", agent="": fire(sid, "PreToolUse", "Edit", agent=agent, file_path=str(repo / path))       # noqa: E731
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
        want("waiting while it is held", str(waits("bbbb", str(repo / "a.py"))), "1")
        fire("aaaa", "Stop")
        want("after the holder's turn", edit("bbbb"), "")
        want("waiting once it is free", str(waits("bbbb", str(repo / "b2.py"))), "0")
        age(lambda s: s["sessions"]["bbbb"]["files"].update({k: (0, "") for k in s["sessions"]["bbbb"]["files"]}))
        want("an old edit", edit("aaaa"), "")
        fire("bbbb", "Stop")
        # cores: a cost is learned from the machine's counters, then takes turns
        want("a command nobody has timed", shell("aaaa", "make all", "m1"), "")
        gauge["busy"] += 5000.0
        age(lambda s: s["calls"]["m1"].update(t=time.time() - 100))
        fire("aaaa", "PostToolBatch", use="m1")
        want("a heavy one, places free", shell("aaaa", "cd x && make all", "m2"), "")
        want("a second heavy one", shell("bbbb", "make all"), "used in turns")
        want("light work beside it", shell("bbbb", "ls -la"), "")
        want("heavy words in quotes", shell("bbbb", "echo 'graphify update'"), "")
        want("a known heavy one", shell("bbbb", "graphify update ."), "used in turns")
        want("in line, still taken", str(waits("bbbb", "cores")), "1")
        fire("aaaa", "PostToolBatch", use="m2")
        want("jumping the line", shell("aaaa", "make all", "m3"), "next in line")
        want("the first in line", str(waits("bbbb", "cores")), "0")
        want("its turn", shell("bbbb", "make all", "m4"), "")
        fire("bbbb", "PostToolBatch", use="m4")
        want("a background one", shell("aaaa", "make all", "m5", run_in_background=True), "")
        fire("aaaa", "PostToolBatch", use="m5")
        want("while it runs in the background", shell("bbbb", "make all"), "used in turns")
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
        # a thing of the workspace's own, one at a time
        fire("cccc", "Stop")
        (repo / "config").mkdir()
        (repo / "config" / "cpu.txt").write_text("# things\nport 3000: npm run dev|vite\ncores: render\nbad: (\n", encoding="utf-8")
        want("the port, free", shell("aaaa", "npm run dev", "d1", run_in_background=True), "")
        fire("aaaa", "PostToolBatch", use="d1")
        want("the port, taken", shell("cccc", "npx vite"), "port 3000 is used in turns")
        want("by itself", shell("aaaa", "npx vite"), "this same session")
        want("words about it", shell("cccc", "echo 'npm run dev'"), "")
        want("other work beside it", shell("cccc", "npm test"), "")
        want("in line for it", str(waits("cccc", "port 3000")), "1")
        fire("aaaa", "Stop")
        want("in line, its turn", str(waits("cccc", "port 3000")), "0")
        want("heavy by the file", shell("aaaa", "render big", "r1"), "")
        age(lambda s: (s["held"][0].update(t=time.time() - 60), s["took"].update({"render big": 360})))
        want("how long is left", shell("cccc", "graphify update ."), "1 min so far, about 5 more")
        fire("aaaa", "PostToolBatch", use="r1")
        os.chdir(repo)
        want("the rules are shown", typed("top")[1], "rule that cannot be read: bad: (")
        os.chdir(kept_dir)
        # helpers of one session
        edit("aaaa", "own.py")
        want("the file its session just edited", edit("aaaa", "own.py", "h1"), "")
        want("a file another helper edits", edit("aaaa", "own.py", "h2"), "this same session")
        want("the main session, meanwhile", edit("aaaa", "own.py"), "this same session")
        want("another session, after the main turn", (fire("aaaa", "Stop"), edit("cccc", "own.py"))[1], "session aaaa")
        fire("aaaa", "SubagentStop", agent="h1")
        want("once the helper is done", edit("cccc", "own.py"), "")
        # it grades and tunes itself
        age(lambda s: s.update(score={}, open=[], gaps=[]))
        edit("cccc", "g.py")
        for _ in range(2):
            edit("aaaa", "g.py")
        edit("cccc", "g.py")
        want("a right refusal, asked twice", json.dumps(look()["score"]["kinds"]["file"]), '"refused": 2, "right": 1}')
        edit("aaaa", "g.py")
        fire("cccc", "Stop")
        want("a needless one", json.dumps(look()["score"]["kinds"]["file"]), '"needless": 1')
        want("a second edit is learned from", str(len(look()["gaps"])), "1")
        want("not from one", str(window(look())), str(FRESH))
        want("quick editors", str(window({"gaps": [10.0] * 50, "score": {}})), "120")
        want("slow editors", str(window({"gaps": [600.0] * 50, "score": {}})), "900")
        want("mostly needless", str(window({"gaps": [600.0] * 50, "score": {"kinds": {"file": {"needless": 20}}}})), "450")
        want("too early", typed("score")[1], "TOO EARLY")
        age(lambda s: s["score"].update(since=time.time() - 9 * 86400))
        want("the grade", typed("score")[1], "EARNS ITS PLACE: 3")
        age(lambda s: s["score"].update(kinds={}))
        want("nothing collided", typed("score")[1], "IDLE")
        edit("cccc", "zebra.py")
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
