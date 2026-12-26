"""guard.running: refuses a Bash kill, pkill, taskkill, systemctl stop or crontab -r that would stop live work.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_running.py --hook
    python guard_running.py --selftest

Why: card 302, bred from running-guard x the guard.envdump pattern (crossover). running-guard checks that a task is
still running; this hook checks every kill and stop that a shell command makes. Live work is a process under the
session (the Claude process that runs this hook) or under cron, crond or atd. A pid that is dead, or outside those
trees, is allowed. A name (pkill NAME, taskkill /IM NAME, systemctl stop UNIT) is matched against the live work's
command lines. The processes are read from /proc, from ps where there is no /proc (macOS), and from a Toolhelp
snapshot on Windows (until 2026-12-19 Windows had no table at all, so the guard refused nothing there: guard.canary's
`pkill -f python` case went through on the Windows runner). A snapshot holds no arguments: there a name is matched
against the program's file name (python.exe) only.
Cost every session: 0 at start; one process scan per Bash command (/proc, ps or the snapshot; no child on Windows).
Measured: not measured.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SCHEDULERS = {"cron", "crond", "atd"}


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
        table[int(entry.name)] = (int(stat.rsplit(")", 1)[1].split()[1]), comm, line)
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


def live_work(table: dict, session: int) -> set[int]:
    """Processes started by this session, or by a scheduler."""
    schedulers = {pid for pid, (_, comm, _) in table.items() if comm in SCHEDULERS}
    return under(table, {session}) | under(table, schedulers)


def targets(command: str) -> list[tuple[str, str]]:
    """(kind, value) for each kill or taskkill /PID (pid), pkill, taskkill /IM or systemctl stop (name) and
    crontab -r in a command line, read with kit.commands as guard.forcepush reads it. taskkill's switches are read as cmd writes them (/PID) and as Git Bash does (//PID)."""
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
            out.append(("name", args[-1]))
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


def judge(command: str, session: int) -> str:
    """The refusal for a shell command, or "" when it stops nothing live."""
    table = proc_table()
    alive = live_work(table, session)
    cronned = under(table, {pid for pid, (_, comm, _) in table.items() if comm in SCHEDULERS})
    # a name is matched without case: macOS runs python as Python (Python.app) and Windows names ignore case, so a
    # case-exact match let `pkill -f python` stop live work on macOS (CI, 2026-12-19)
    for kind, value in targets(command):
        for pid in sorted(alive):
            _, comm, line = table[pid]
            hit = ((kind == "pid" and int(value) == pid) or (kind == "name" and value.lower() in (comm + "\n" + line).lower())
                   or (kind == "cron" and pid in cronned))
            if hit:
                return (f"guard.running: pid {pid} ({comm}) is live work started by this session or a scheduled job. "
                        "Ask Max before stopping it.")
    return ""


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    why = judge(kit.command(ev), os.getppid())
    return kit.deny(why) if why else None


def selftest() -> int:
    if not proc_table():
        print("guard.running: SKIPPED, no /proc, no ps and no process snapshot on this system")
        return 0
    bad = []
    # the children are this Python (Windows has no `sleep` or `true` program); its file name is the name pkill is given
    child = subprocess.Popen([sys.executable, "-S", "-c", "import time; time.sleep(30)"])
    done = subprocess.Popen([sys.executable, "-S", "-c", ""])
    done.wait()
    # the child's name as this system's table shows it: macOS's framework Python runs as `Python`, never `python3.12`
    name = proc_table().get(child.pid, (0, Path(sys.executable).name, ""))[1]
    name = name[:-4] if name.lower().endswith(".exe") else name
    try:
        bad += ["a kill of live work was allowed"] * (str(child.pid) not in judge(f"kill {child.pid}", os.getpid()))
        bad += kit.refuses(reply, f"kill {child.pid}", f"kill -0 {child.pid}")
        bad += ["a pkill by the name of live work was allowed"] * ("guard.running" not in judge(f"pkill -f {name}", os.getpid()))
        bad += ["a pkill by the name of live work in other case was allowed"] * (    # macOS's python is Python
            "guard.running" not in judge(f"pkill -f {name.swapcase()}", os.getpid()))
        bad += ["a taskkill of live work was allowed"] * (str(child.pid) not in judge(f"taskkill //F //PID {child.pid}", os.getpid())
                                                          or "guard.running" not in judge(f"taskkill /IM {name}* /F", os.getpid()))
        bad += ["taskkill's targets were misread"] * (targets("taskkill.exe /F /PID 12 /T; taskkill //IM a.exe") != [("pid", "12"), ("name", "a.exe")])
        bad += [f"live work was not protected: {line.replace(str(child.pid), 'PID')}" for line in
                kit.disguised(f"kill -9 {child.pid}") + kit.disguised(f"pkill -f {name}") if not judge(line, os.getpid())]
        bad += [f"a line that only names a kill was refused: {line}" for line in (f"echo kill {child.pid}", f"git commit -m 'kill {child.pid}'")
                if judge(line, os.getpid())]
        bad += ["a kill by a name no live work has was refused"] * (judge("pkill no-such-program-here", os.getpid()) != "")
        bad += ["a kill of a dead pid was refused"] * (judge(f"kill {done.pid}", os.getpid()) != "")
        bad += ["a kill outside the session was refused"] * (judge(f"kill {os.getppid()}", os.getpid()) != "")
        bad += ["kill -0 (a liveness probe) was refused"] * (judge(f"kill -0 {child.pid}", os.getpid()) != ""
                                                           or judge(f"kill -s 0 {child.pid}", os.getpid()) != "")
        bad += ["a plain command was refused"] * (judge("ls -la", os.getpid()) != "")
    finally:
        child.kill()
        child.wait()
    return kit.report("guard.running", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
