"""dusk.leaks: lists the background processes a session left running when it ends. Lists only; kills nothing.

Card 264, bred from orphans.unref x idle-load-sweeper (pollination: the sweeper's two samples a few seconds apart,
applied to the child processes the session left running).

    SessionEnd hook:  python -S -B .claude/hooks/dusk_leaks.py --hook    samples the session's children twice, 2 s apart
    python dusk_leaks.py --selftest

The session pid is this hook's parent (os.getppid()). Children are read from /proc: a child alive at both samples is
listed with its command and its CPU ticks used between them. Nothing is written when none is alive; the file is then
removed. Output goes to scratch/dusk/leaks.txt in the git folder, never tracked. Without /proc it reads ps (macOS); with neither
it writes nothing. Stdlib only.
Cost every session: 0 at start; one hook run of 2 s at the end, only when the session has children.
Measured: not measured. Dies if two weeks pass with no leak found on real sessions.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SAMPLE = 2.0


def leaks_where(top: Path) -> Path:
    return kit.home(top) / "scratch" / "dusk" / "leaks.txt"


def ticks_of(cpu: str) -> int:
    """ps cputime ([[dd-]hh:]mm:ss[.cc]) as hundredths of a second."""
    days, _, clock = cpu.rpartition("-")
    secs = 0.0
    for part in clock.split(":"):
        secs = secs * 60 + float(part)
    return int((secs + 86400 * int(days or 0)) * 100)


def children_via_ps(pid: int) -> dict:
    """The same listing from ps, for systems with no /proc (macOS); {} where ps is missing too (Windows)."""
    try:
        out = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,cputime=,command="], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    found = {}
    for row in out.splitlines():
        got = re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)\s*(.*)$", row)
        if got and int(got.group(2)) == pid:
            try:
                found[int(got.group(1))] = (got.group(4).strip() or f"[{got.group(1)}]", ticks_of(got.group(3)))
            except ValueError:
                continue
    return found


def children_of(pid: int) -> dict:
    """pid -> (command, CPU ticks) for each direct child of pid, read from /proc (or from ps with no /proc)."""
    if not Path("/proc").is_dir():
        return children_via_ps(pid)
    found = {}
    for entry in Path("/proc").glob("[0-9]*"):
        try:
            rest = (entry / "stat").read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[1].split()
            if int(rest[1]) != pid:
                continue
            ticks = int(rest[11]) + int(rest[12])
            cmd = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
            found[int(entry.name)] = (cmd or f"[{entry.name}]", ticks)
        except (OSError, ValueError, IndexError):
            continue
    return found


def leaks_in(session: int, seconds: float = SAMPLE) -> list:
    """(pid, command, CPU ticks used between the samples) for each child alive at both, minus this process."""
    first = children_of(session)
    if not first:
        return []
    time.sleep(seconds)
    second = children_of(session)
    return [(pid, cmd[:200], second[pid][1] - ticks) for pid, (cmd, ticks) in first.items()
            if pid in second and pid != os.getpid()]


def store(top: Path, rows: list) -> None:
    where = leaks_where(top)
    if not rows:
        where.unlink(missing_ok=True)
        return
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text("".join(f"{pid}\t{used}\t{cmd}\n" for pid, cmd, used in rows), encoding="utf-8")


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "SessionEnd":
        store(kit.root(ev), leaks_in(os.getppid()))
    return None


def selftest() -> int:
    if not Path("/proc").is_dir() and not children_via_ps(os.getppid()):
        print("DUSK LEAKS: SKIPPED, no /proc and no ps on this system")
        return 0
    top = kit.sandbox()
    bad = []
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        rows = leaks_in(os.getpid(), 0.2)
        bad += ["a live child was not listed"] * (child.pid not in [r[0] for r in rows])
        store(top, rows)
        bad += ["the listing file was not written"] * (not leaks_where(top).is_file())
        bad += ["the listing has no command"] * (not leaks_where(top).is_file()
                                                 or "time.sleep" not in leaks_where(top).read_text(encoding="utf-8"))
    finally:
        child.kill()
        child.wait()
    bad += ["a pid with no children was listed"] * (leaks_in(999999999, 0.0) != [])
    store(top, [])
    bad += ["an empty listing left a file"] * leaks_where(top).exists()
    return kit.report("DUSK LEAKS", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
