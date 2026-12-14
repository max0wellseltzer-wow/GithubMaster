"""nap.lock: a named pid lock, so two detached background jobs cannot overlap.

    python nap_lock.py acquire NAME [PID]     takes NAME for PID (default: this process); exit 1 if a live pid holds it
    python nap_lock.py release NAME           drops NAME
    python nap_lock.py --selftest

Card 275, bred from sleep.runner x breaker.trip (symbiogenesis: the runner starts jobs, the child refuses a second one
while the first lives). The lock is <git folder>/nap/NAME.pid. A pid counts as alive when /proc/<pid> exists (os.kill(pid, 0) where there is no /proc, the Windows API on Windows); a lock
whose pid is dead is cleared and taken again, so a crash never leaves a job locked out. Hooks call acquire before any
detached job; a detached job passes its own pid. Silent when it takes the lock; prints one line when it refuses.
Stdlib only; no model, no network. Cost every session: 0 bytes at start (it runs only when a hook calls it).
Measured: not measured.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def lock_file(top: Path, name: str) -> Path:
    """The pid file for NAME in this worktree's git folder; falls back to .git when git is not there."""
    got = subprocess.run(["git", "-C", str(top), "rev-parse", "--path-format=absolute", "--git-dir"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    folder = Path(got.stdout.strip()) if got.returncode == 0 and got.stdout.strip() else top / ".git"
    return folder / "nap" / f"{name}.pid"


def alive(pid: int) -> bool:
    """True when pid is a running process: /proc where it exists, the Windows API on Windows, else signal 0."""
    if pid <= 0:
        return False
    if os.path.isdir("/proc"):
        return os.path.isdir(f"/proc/{pid}")
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        got = kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
        kernel.CloseHandle(ctypes.c_void_p(handle))
        return bool(got) and code.value == 259                  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True                                             # alive, owned by another user
    except (OSError, OverflowError):
        return False
    return True


def take(top: Path, name: str, pid: int) -> tuple:
    """(True, "") when NAME is taken for pid; (False, reason) when a live pid holds it."""
    path = lock_file(top, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                holder = int(path.read_text(encoding="utf-8").strip())
            except (OSError, ValueError):
                holder = 0
            if holder and alive(holder):
                return False, f"{name} is held by pid {holder}"
            path.unlink(missing_ok=True)           # a dead holder: clear the stale lock and try once more
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(str(pid))
        return True, ""
    return False, f"{name} could not be taken"


def drop(top: Path, name: str) -> None:
    lock_file(top, name).unlink(missing_ok=True)


def dead_pid() -> int:
    pid = 4_000_000
    while alive(pid):
        pid -= 1
    return pid


def selftest() -> int:
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(top)], check=False)
    ok, _ = take(top, "job", os.getpid())
    bad += ["the first take was refused"] * (not ok)
    second, why = take(top, "job", os.getpid())
    bad += [f"a second take got in: {why}"] * second
    drop(top, "job")
    again, _ = take(top, "job", os.getpid())
    bad += ["a dropped lock was not taken again"] * (not again)
    drop(top, "job")
    lock_file(top, "job").parent.mkdir(parents=True, exist_ok=True)
    lock_file(top, "job").write_text(str(dead_pid()), encoding="utf-8")
    stale, _ = take(top, "job", os.getpid())
    bad += ["a dead holder kept the lock"] * (not stale)
    drop(top, "job")
    return report(bad)


def report(bad: list) -> int:
    for item in bad:
        print("  " + item)
    print("nap.lock FAILED" if bad else "nap.lock OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 3 or sys.argv[1] not in ("acquire", "release"):
        sys.exit("usage: nap_lock.py acquire|release NAME [PID]")
    here = Path.cwd()
    if sys.argv[1] == "release":
        drop(here, sys.argv[2])
        sys.exit(0)
    took, why = take(here, sys.argv[2], int(sys.argv[3]) if sys.argv[3:] else os.getpid())
    if not took:
        print(why)
    sys.exit(0 if took else 1)
