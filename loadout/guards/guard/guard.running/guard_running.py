"""guard.running: refuses a Bash kill, pkill, systemctl stop or crontab -r that would stop live work.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/guard_running.py --hook
    python guard_running.py --selftest

Why: card 302, bred from running-guard x the guard.envdump pattern (crossover). running-guard checks that a task is
still running; this hook checks every kill and stop that a shell command makes. Live work is a process under the
session (the Claude process that runs this hook) or under cron, crond or atd. A pid that is dead, or outside those
trees, is allowed. A name (pkill NAME, systemctl stop UNIT) is matched against the live work's command lines.
Cost every session: 0 at start; one /proc scan per shell command that names kill, pkill, systemctl or crontab.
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

SPLIT = re.compile(r"\|\||&&|[;|\n]")
SCHEDULERS = {"cron", "crond", "atd"}


def ps_table() -> dict[int, tuple[int, str, str]]:
    """The same table from ps, for systems with no /proc (macOS); {} where ps is missing too (Windows)."""
    try:
        out = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,ucomm=,command="], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    table = {}
    for row in out.splitlines():
        got = re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)\s*(.*)$", row)
        if got:
            table[int(got.group(1))] = (int(got.group(2)), got.group(3), got.group(4))
    return table


def proc_table() -> dict[int, tuple[int, str, str]]:
    """pid -> (parent pid, command name, command line) for every process /proc (or else ps) can show."""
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
    """(kind, value) for each kill (pid), pkill or systemctl stop (name) and crontab -r in a command line."""
    out = []
    for part in SPLIT.split(command):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        if not words:
            continue
        head, args = words[0].rsplit("/", 1)[-1], [w for w in words[1:] if not w.startswith("-")]
        if head == "kill":
            probe = "-0" in words or "--signal=0" in words or any(a in ("-s", "-n", "--signal") and b == "0" for a, b in zip(words, words[1:]))
            if probe:
                continue        # signal 0 only asks whether the pid is alive
            out += [("pid", w) for w in args if w.isdigit()]
        elif head in ("pkill", "killall") and args:
            out.append(("name", args[-1]))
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
    for kind, value in targets(command):
        for pid in sorted(alive):
            _, comm, line = table[pid]
            hit = ((kind == "pid" and int(value) == pid) or (kind == "name" and (value in comm or value in line))
                   or (kind == "cron" and pid in cronned))
            if hit:
                return (f"guard.running: pid {pid} ({comm}) is live work started by this session or a scheduled job. "
                        "Ask Max before stopping it.")
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Bash":
        return None
    why = judge(kit.command(ev), os.getppid())
    return kit.deny(why) if why else None


def selftest() -> int:
    if not proc_table():
        print("guard.running: SKIPPED, no /proc and no ps on this system")
        return 0
    bad = []
    child = subprocess.Popen(["sleep", "30"])
    done = subprocess.Popen(["true"])
    done.wait()
    try:
        bad += ["a kill of live work was allowed"] * (str(child.pid) not in judge(f"kill {child.pid}", os.getpid()))
        bad += ["a pkill by the name of live work was allowed"] * ("guard.running" not in judge("pkill sleep", os.getpid()))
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
