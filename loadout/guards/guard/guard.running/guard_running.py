"""guard.running: refuses a Bash kill, pkill, taskkill, systemctl stop or crontab -r that would stop work this session did not start.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_running.py --hook
    python guard_running.py --selftest

Why: card 302, bred from running-guard x the guard.envdump pattern (crossover). running-guard checks that a task is
still running; this hook checks every kill and stop that a shell command makes. What this session started it may stop:
everything under its Claude process, and what a closed shell of it left behind (a server started with `&` hangs under
init; on Linux and macOS its environment still names Claude Code and the session). Everything else that is alive is
someone else's: the owner's own server, a cron job, another session's test run, the Claude process itself. Stopping
that is refused, until the owner has a say: a last message of theirs that asks to stop something lets it through, and
so does any answer given after the refusal of that same stop. Until 2026-12-24 it was the other way round: it held a session back from
ending its own dev server and let the owner's be stopped.
A pid that is dead is allowed, and so is one whose origin cannot be told (its parent is gone and its environment cannot
be read: Windows). A name is matched as the command matches it: `pkill NAME` and killall against the program's name,
`pkill -f` against the whole command line, taskkill /IM against the file name, systemctl stop against both. A name the
shell has still to fill in ($NAME) is not judged. The processes are read from /proc, from ps where there is no /proc
(macOS), and from a Toolhelp snapshot on Windows (it holds no arguments, only the program's file name).
Cost every session: 0 at start; one process scan per Bash command that stops something, no scan for any other command.
Measured: not measured.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SCHEDULERS = {"cron", "crond", "atd"}
STATE = "guard_running.json"            # what was refused, and how often the owner had spoken by then: the newest session's
TO_STOP = re.compile(r"\b(?:stop|kill|end|quit|restart|re-start|close|shut|terminate|free)\w*\b", re.I)


def ps_table() -> dict[int, tuple[int, str, str]]:
    """The same table from ps, for systems with no /proc (macOS); {} where ps is missing too. -ww: BSD ps cuts the
    command at the terminal width (about 80 columns when not a terminal), which cut a long interpreter path before its
    name on the macOS runner and let a pkill of live work through (CI, 2026-12-19)."""
    try:
        out = subprocess.run(["ps", "-A", "-ww", "-o", "pid=,ppid=,ucomm=,command="], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    table = {}
    for row in out.splitlines():
        got = re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)\s*(.*)$", row)
        if got:
            table[int(got.group(1))] = (int(got.group(2)), got.group(3), got.group(4))
    return table


def win_table() -> dict[int, tuple[int, str, str]]:
    """The same table on Windows, from one Toolhelp snapshot (kernel32, no child process). It names each process's
    program file and parent, not its arguments, so the command line is the file name too. An entry with no thread
    left (ended, kept only by a handle someone still holds) is not a live process and is left out. {} on any error."""
    try:
        import ctypes
        from ctypes import wintypes

        class Entry(ctypes.Structure):                  # PROCESSENTRY32W
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                        ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                        ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD),
                        ("szExeFile", wintypes.WCHAR * 260)]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        for step in (kernel.Process32FirstW, kernel.Process32NextW):
            step.restype, step.argtypes = wintypes.BOOL, [wintypes.HANDLE, ctypes.POINTER(Entry)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        snap = kernel.CreateToolhelp32Snapshot(2, 0)    # TH32CS_SNAPPROCESS
        if snap in (None, ctypes.c_void_p(-1).value):   # INVALID_HANDLE_VALUE
            return {}
        table, entry = {}, Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        try:
            more = kernel.Process32FirstW(snap, ctypes.byref(entry))
            while more:
                if entry.cntThreads and entry.th32ProcessID:        # pid 0 is the idle process, its own parent
                    table[int(entry.th32ProcessID)] = (int(entry.th32ParentProcessID), entry.szExeFile, entry.szExeFile)
                more = kernel.Process32NextW(snap, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(snap)
        return table
    except (OSError, AttributeError, ImportError, ValueError):
        return {}


def proc_table() -> dict[int, tuple[int, str, str]]:
    """pid -> (parent pid, command name, command line) for every process /proc (or else ps, or Windows) can show."""
    if os.name == "nt":
        return win_table()
    if not Path("/proc").is_dir():
        return ps_table()
    table = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text(encoding="utf-8", errors="replace")
            comm = (entry / "comm").read_text(encoding="utf-8", errors="replace").strip()
            line = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
        except OSError:
            continue
        state, parent = stat.rsplit(")", 1)[1].split()[:2]
        if state != "Z":                                # ended, only its row is left: nothing to stop
            table[int(entry.name)] = (int(parent), comm, line)
    return table


def under(table: dict, roots: set[int]) -> set[int]:
    """Every process that descends from one of the roots (the roots themselves excluded)."""
    found, grew = set(), True
    while grew:
        grew = False
        for pid, (parent, _, _) in table.items():
            if pid not in found and (parent in roots or parent in found):
                found.add(pid)
                grew = True
    return found


def is_claude(comm: str, line: str) -> bool:
    """The Claude Code program itself, by its name or by what the interpreter runs; never a file in some .claude/."""
    first = [w.replace("\\", "/") for w in line.split(" ")[:2]]
    return comm.lower() in ("claude", "claude.exe") or any(
        w.rsplit("/", 1)[-1].lower() in ("claude", "claude.exe") or "/claude-code/" in w for w in first)


def session_pid(table: dict, start: int) -> int:
    """The Claude process this hook runs under: the nearest one above `start`, or `start` when none is seen."""
    pid = start
    for _ in range(40):
        if pid not in table:
            break
        if is_claude(*table[pid][1:]):
            return pid
        pid = table[pid][0]
    return start


def marks(pid: int) -> str:
    """The environment a process was started with, as text; "" when it cannot be read."""
    try:
        if Path("/proc").is_dir():
            return Path(f"/proc/{pid}/environ").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        if os.name != "nt":
            return subprocess.run(["ps", "eww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def foreign(table: dict, pid: int, own: set[int], session: int, sid: str = "") -> bool:
    """True when a live process is someone else's: not under this session, and not left behind by it."""
    if pid in own or pid == session:
        return pid == session                           # Claude itself is nobody's to stop
    env = marks(pid)
    if re.search(r"\bCLAUDECODE=1\b", env):
        named = re.search(r"\bCLAUDE_CODE_SESSION_ID=(\S+)", env)
        return bool(named and sid and named.group(1) != sid)
    parent = table[pid][0]
    orphan = parent != 0 and (parent == 1 or parent not in table)
    return Path("/proc").is_dir() or not orphan         # elsewhere an orphan may be this session's: not known, so allowed


def targets(command: str) -> list[tuple[str, str]]:
    """(kind, value) for each kill or taskkill /PID (pid), pkill and killall (comm, or line for pkill -f), taskkill /IM
    or systemctl stop (name) and crontab -r in a command line, read with kit.commands as guard.forcepush reads it. taskkill's switches are read as cmd writes them (/PID) and as Git Bash does (//PID)."""
    out = []
    for words in kit.commands(command, slashes=os.name == "nt"):
        while words[:1] == ["rtk"]:
            words = words[2:] if words[1:2] == ["proxy"] else words[1:]
        if not words:
            continue
        head, args = words[0], [w for w in words[1:] if not w.startswith("-")]
        if head == "kill":
            probe = "-0" in words or "--signal=0" in words or any(a in ("-s", "-n", "--signal") and b == "0" for a, b in zip(words, words[1:]))
            if probe:
                continue        # signal 0 only asks whether the pid is alive
            out += [("pid", w) for w in args if w.isdigit()]
        elif head in ("pkill", "killall") and args:
            full = head == "pkill" and any(w == "--full" or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", w) and not w.isupper() for w in words[1:])
            out.append(("line" if full else "comm", args[-1]))
        elif head.lower() in ("taskkill", "taskkill.exe"):
            for switch, value in zip(words[1:], words[2:]):
                kind = {"/pid": "pid", "/im": "name"}.get("/" + switch.lstrip("/").lower()) if switch.startswith("/") else None
                if kind == "name" or (kind == "pid" and value.isdigit()):
                    out.append((kind, value.rstrip("*")))           # /IM python* : the name up to the star
        elif head == "systemctl" and "stop" in args and args[-1] != "stop":
            out.append(("name", args[-1]))
        elif head == "crontab" and "-r" in words:
            out.append(("cron", "crontab -r"))
    return out


def hits(kind: str, value: str, pid: int, comm: str, line: str) -> bool:
    """Whether a target means this process. Without case: macOS runs python as Python (Python.app) and Windows names
    ignore case, so a case-exact match let `pkill -f python` stop live work on macOS (CI, 2026-12-19)."""
    if kind == "pid":
        return int(value) == pid
    if kind == "name":
        return value.removesuffix(".service").lower() in (comm + "\n" + line).lower()
    try:
        return bool(re.search(value, comm if kind == "comm" else line, re.I))
    except re.error:
        return value.lower() in (comm if kind == "comm" else line).lower()


def judge(command: str, session: int, sid: str = "") -> str:
    """The refusal for a shell command, or "" when it stops nothing that is someone else's."""
    wanted = [(kind, value) for kind, value in targets(command) if value and not re.search(r"\$[\w({$]|`", value)]
    table = proc_table() if wanted else {}
    if not table:
        return ""
    own = under(table, {session})
    cronned = under(table, {pid for pid, (_, comm, _) in table.items() if comm in SCHEDULERS})
    for kind, value in wanted:
        for pid, (_, comm, line) in sorted(table.items()):
            hit = pid in cronned if kind == "cron" else hits(kind, value, pid, comm, line)
            if hit and foreign(table, pid, own, session, sid):
                what = " ".join(w.replace("\\", "/").rsplit("/", 1)[-1] for w in line.split(" ")[:3])[:60] or comm
                whose = "Claude itself" if pid == session else "a scheduled job" if pid in cronned else "not started by this session"
                return (f"guard.running: pid {pid} ({what}) is {whose}. Tell the owner what it is and why it should stop, "
                        "and ask them; after their answer the same command passes.")
    return ""


def words(row: dict) -> str:
    """What the person typed in a transcript row, without what the program put beside it."""
    body = (row.get("message") or {}).get("content")
    parts = [str(b.get("text") or "") for b in body if isinstance(b, dict)] if isinstance(body, list) else [str(body or "")]
    return "\n".join(kit.from_person(part) for part in parts)


def answered(ev: dict) -> bool:
    """The owner has had a say: their last message asks to stop something, or they wrote since this same stop was refused.
    Remembers a refusal it does not lift, with the number of messages the owner had written by then."""
    said = [words(row) for row in kit.transcript(ev) if kit.person_row(row)]
    if said and TO_STOP.search(kit.own_words(said[-1])):
        return True
    top, sid, what = kit.root(ev), str(ev.get("session_id") or "x"), json.dumps(targets(kit.command(ev)))
    asked = kit.load(top, STATE).get(sid)
    asked = asked if isinstance(asked, dict) else {}
    if isinstance(asked.get(what), int):
        return len(said) > asked[what]
    kit.save(top, STATE, {sid: {**asked, what: len(said)}})
    return False


def reply(ev: dict, session: int = 0) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash" or not targets(kit.command(ev)):
        return None
    why = judge(kit.command(ev), session or session_pid(proc_table(), os.getppid()), str(ev.get("session_id") or ""))
    return kit.deny(why) if why and not answered(ev) else None


def selftest_session() -> list:
    """The hook finds its own session: what runs under the Claude above it is this session's to stop."""
    global proc_table
    real, claude, server = proc_table, 99_000_001, 99_000_002              # pids past any system's: nothing is read about them
    proc_table = lambda: {claude: (7, "claude", "claude"), os.getppid(): (claude, "sh", "sh -c hook"),  # noqa: E731
                          server: (claude, "node", "node server.js")}
    try:
        answer = reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(kit.sandbox()),
                        "tool_input": {"command": f"kill {server}"}})
    finally:
        proc_table = real
    return ["what the session started could not be stopped through its own hook"] * (answer is not None)


def selftest_tables() -> list:
    """The process tables of the two other systems, asked here with stand-ins for what only those systems have."""
    global ps_table
    if os.name == "nt":
        return []
    import ctypes

    rows = [(0, 1, 0, "idle"), (11, 3, 1, "live.exe"), (12, 0, 1, "ended.exe")]     # (pid, threads, parent, file)

    def walk(_snap, ref):
        if not rows_left:
            return 0
        entry = ref._obj
        entry.th32ProcessID, entry.cntThreads, entry.th32ParentProcessID, entry.szExeFile = rows_left.pop(0)
        return 1

    class Kernel:
        CreateToolhelp32Snapshot = staticmethod(lambda flags, pid: 5)
        Process32FirstW = staticmethod(lambda snap, ref: walk(snap, ref))
        Process32NextW = staticmethod(lambda snap, ref: walk(snap, ref))
        CloseHandle = staticmethod(lambda snap: 1)

    rows_left, had, is_dir, real_ps = list(rows), getattr(ctypes, "WinDLL", None), Path.is_dir, ps_table
    try:
        ctypes.WinDLL = lambda *a, **k: Kernel
        windows = win_table()
        Path.is_dir = lambda self: False if self.as_posix() == "/proc" else is_dir(self)        # macOS has no /proc
        ps_table = lambda: {11: (1, "from-ps", "from-ps")}  # noqa: E731
        no_proc = proc_table()
    finally:
        Path.is_dir, ps_table = is_dir, real_ps
        if had is None:
            del ctypes.WinDLL
        else:
            ctypes.WinDLL = had
    return (["on Windows, the idle process or an ended one was listed as running"] * (windows != {11: (1, "live.exe", "live.exe")})
            + ["where there is no /proc, the processes were not read from ps"] * (no_proc != {11: (1, "from-ps", "from-ps")}))


def selftest() -> int:
    if not proc_table():
        print("guard.running: SKIPPED, no /proc, no ps and no process snapshot on this system")
        return 0
    bad = [f"{said} gave {got!r}" for said, got, want in (       # the ring's questions (ringGHM.py tests), the ones worth keeping
        ("Claude run by a shell, by its name on the line", is_claude("sh", "sh claude.exe hook"), True),
        ("Claude by its program name alone", is_claude("claude", "sh"), True),
        ("no process table", session_pid({}, 123), 123),
        ("another pid", hits("pid", "31917", 23, "migration/1", "31917"), False),
        ("a name that is nowhere", hits("name", "redis", 67, "hwrng", ""), False),
        ("a name in other case", hits("name", "python", 67, "Python", ""), True),
        ("a pattern no regex can read", hits("line", "a(", 67, "x", "run a( now"), True)) if got is not want and got != want]
    clean = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}     # as the owner's own shell starts it
    # the children are this Python (Windows has no `sleep` or `true` program); its file name is the name pkill is given
    child = subprocess.Popen([sys.executable, "-S", "-c", "import time; time.sleep(30)  # my-dev-server"], env=clean)
    done = subprocess.Popen([sys.executable, "-S", "-c", ""])
    done.wait()
    # another session's Claude: the child does not descend from it, so for that session the child is the owner's
    other = subprocess.Popen([sys.executable, "-S", "-c", "import time; time.sleep(30)  # another"], env=clean)
    marked = subprocess.Popen([sys.executable, "-S", "-c", "import time; time.sleep(30)  # left-behind"], env={**clean, "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "s1"})
    # the child's name as this system's table shows it: macOS's framework Python runs as `Python`, never `python3.12`
    name = proc_table().get(child.pid, (0, Path(sys.executable).name, ""))[1]
    name = name[:-4] if name.lower().endswith(".exe") else name
    mine, theirs = os.getpid(), other.pid
    try:
        bad += [f"the session was held back from ending its own work: {line}" for line in
                (f"kill {child.pid}", f"kill -9 {child.pid}", "pkill -f my-dev-server") if judge(line, mine)]
        bad += ["work the session did not start could be stopped"] * (str(child.pid) not in judge(f"kill {child.pid}", theirs))
        bad += ["a pkill by the name of the owner's work was allowed"] * (os.name != "nt" and "guard.running" not in judge("pkill -f my-dev-server", theirs))
        bad += ["a pkill by the owner's work in other case was allowed"] * (    # macOS's python is Python
            "guard.running" not in judge(f"pkill {name.swapcase()}", theirs))
        bad += ["a taskkill of the owner's work was allowed"] * (str(child.pid) not in judge(f"taskkill //F //PID {child.pid}", theirs)
                                                                 or "guard.running" not in judge(f"taskkill /IM {name}* /F", theirs))
        bad += kit.refuses(lambda ev: reply(ev, theirs), f"kill {child.pid}", f"kill -0 {child.pid}", cwd=str(kit.sandbox()))
        bad += ["taskkill's targets were misread"] * (targets("taskkill.exe /F /PID 12 /T; taskkill //IM a.exe") != [("pid", "12"), ("name", "a.exe")])
        bad += [f"the owner's work was not protected: {line.replace(str(child.pid), 'PID')}" for line in
                kit.disguised(f"kill -9 {child.pid}") + kit.disguised(f"pkill {name}") if not judge(line, theirs)]
        bad += [f"a line that only names a kill was refused: {line}" for line in (f"echo kill {child.pid}", f"git commit -m 'kill {child.pid}'")
                if judge(line, theirs)]
        bad += ["a kill by a name nothing running has was refused"] * (judge("pkill no-such-program-here", theirs) != "")
        bad += ["a plain pkill matched a word of the command line, which only -f reads"] * (judge("pkill my-dev-server", theirs) != "")
        bad += ["a name the shell has still to fill in was guessed at"] * (judge('pkill -f "$NAME"', theirs) != "")
        bad += ["a kill of a dead pid was refused"] * (judge(f"kill {done.pid}", theirs) != "")
        bad += ["the session's own Claude could be stopped"] * (judge(f"kill {theirs}", theirs) == "")
        bad += ["kill -0 (a liveness probe) was refused"] * (judge(f"kill -0 {child.pid}", theirs) != ""
                                                           or judge(f"kill -s 0 {child.pid}", theirs) != "")
        bad += ["a plain command was refused"] * (judge("ls -la", theirs) != "")
        if Path("/proc/self/environ").is_file():        # a server whose shell has gone hangs under init: its marks still name its session
            bad += ["what this session left in the background was called someone else's"] * (judge(f"kill {marked.pid}", theirs, "s1") != "")
            bad += ["what another session runs was called this session's"] * (judge(f"kill {marked.pid}", theirs, "s2") == "")
        top = kit.sandbox()
        talk = top / "t.jsonl"
        said = lambda *texts: talk.write_text("".join(json.dumps({"type": "user", "message": {"role": "user", "content": t}}) + "\n" for t in texts), encoding="utf-8")  # noqa: E731
        ev = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(top), "session_id": "s9", "transcript_path": str(talk),
              "tool_input": {"command": f"kill {child.pid}"}}
        said("run the tests")
        bad += ["the owner's process could be stopped unasked"] * (reply(ev, theirs) is None or reply(ev, theirs) is None)
        said("run the tests", "yes, go ahead")
        bad += ["refused again after the owner answered"] * (reply(ev, theirs) is not None)
        bad += ["one answer let every later stop through"] * (reply({**ev, "tool_input": {"command": f"kill {marked.pid}"}}, theirs) is None)
        said("run the tests", "yes, go ahead", "now stop my dev server and start the new one")
        bad += ["refused what the owner asked for"] * (reply({**ev, "session_id": "s10"}, theirs) is not None)
        said([{"type": "text", "text": "stop my dev server"}])        # a message with a picture or a file is a list of parts
        bad += ["refused what the owner asked for in a message of parts"] * (reply({**ev, "session_id": "s11"}, theirs) is not None)
        bad += selftest_session()
        bad += selftest_tables()
    finally:
        for proc in (child, other, marked):
            proc.kill()
            proc.wait()
    return kit.report("guard.running", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
