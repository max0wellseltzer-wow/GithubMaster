"""mem_gate - run a heavy command only when the box has RAM headroom (and optionally the pen is free).

Backs the `memory-gate` skill. Generalizes the free-RAM watcher this workspace hand-rolls:
poll free memory; the instant it is above a threshold, FIRE the command; otherwise keep waiting
up to a time budget, then report DEFERRED with the last reading. Never OOMs the box, never blocks
forever, always prints a real number. Pure stdlib; Windows-first with Linux/psutil fallbacks.

    python mem_gate.py --need-mb 1000 --budget-min 240 -- python experiments/longhold_reversion.py
    python mem_gate.py --need-mb 1000 --require-pen-free -- <cmd>     # also wait for tv_core.writer NONE
    python mem_gate.py --selftest                                    # self-check (must be able to fail)

Exit codes: the fired command's own exit code; 0 on an honest DEFER (deferral is not a failure);
2 on bad arguments. The DEFER line starts with "DEFERRED" so a caller can grep for it.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time


def free_mb() -> int:
    """Best-effort free physical memory in MB. Tries psutil, then Windows (wmic / PowerShell CIM),
    then Linux /proc/meminfo. Raises RuntimeError if none work (caller decides what to do)."""
    # 1) psutil if present (most reliable, cross-platform)
    try:
        import psutil  # type: ignore

        return int(psutil.virtual_memory().available / (1024 * 1024))
    except Exception:
        pass
    # 2) Windows: wmic (present on this box) then PowerShell CIM
    if sys.platform.startswith("win"):
        if shutil.which("wmic"):
            try:
                out = subprocess.run(["wmic", "OS", "get", "FreePhysicalMemory"],
                                     capture_output=True, text=True, timeout=20).stdout
                for tok in out.split():
                    if tok.isdigit():
                        return int(int(tok) / 1024)  # KB -> MB
            except Exception:
                pass
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            try:
                out = subprocess.run(
                    [ps, "-NoProfile", "-Command",
                     "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                    capture_output=True, text=True, timeout=25).stdout.strip()
                if out.split():
                    return int(int(out.split()[0]) / 1024)  # KB -> MB
            except Exception:
                pass
    # 3) Linux: MemAvailable from /proc/meminfo
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(int(line.split()[1]) / 1024)  # KB -> MB
    except Exception:
        pass
    raise RuntimeError("could not read free memory on this platform")


def pen_free() -> bool:
    """True if the tv_core.writer pen reports NONE (no current writer). Portable across projects: if there is
    no pen system here (the command can't run / returns non-zero, e.g. module not found), there is nothing to
    wait on, so treat the pen as free. Only a status that runs and does NOT say NONE counts as held."""
    try:
        r = subprocess.run([sys.executable, "-m", "tv_core.writer", "status"],
                           capture_output=True, text=True, timeout=20)
    except Exception:
        return True                      # cannot even run it -> no pen system to wait on
    if r.returncode != 0:
        return True                      # no tv_core.writer in this project -> nothing to wait on
    return "NONE" in r.stdout.upper()


def gate(need_mb: int, budget_min: float, interval_sec: float, require_pen_free: bool,
         cmd: list[str], *, _now=time.time, _sleep=time.sleep, _free=free_mb, _pen=pen_free,
         _run=None) -> int:
    """Poll until there is headroom, then run cmd. Returns cmd's exit code, or 0 if it defers.
    The clock/sleep/readers are injectable so the selftest can drive it deterministically."""
    run = _run if _run is not None else (lambda c: subprocess.run(c).returncode)
    deadline = _now() + budget_min * 60.0
    last = None
    first = True
    while first or _now() < deadline:
        first = False
        try:
            last = _free()
        except RuntimeError as e:
            print(f"DEFERRED: cannot read memory ({e})", flush=True)
            return 0
        ok_mem = last >= need_mb
        ok_pen = (not require_pen_free) or _pen()
        if ok_mem and ok_pen:
            penmsg = ", pen free" if require_pen_free else ""
            print(f"GREENLIGHT: {last} MB free (need {need_mb}){penmsg} -- running: {' '.join(cmd)}",
                  flush=True)
            return run(cmd)
        if _now() >= deadline:
            break
        _sleep(interval_sec)
    why = f"{last} MB free < need {need_mb} MB" if (last is not None and last < need_mb) \
        else "pen still held" if require_pen_free else f"last {last} MB"
    print(f"DEFERRED after ~{budget_min:g} min: {why} -- box never freed up; command not run", flush=True)
    return 0


def _selftest() -> bool:
    ok = {}
    # free_mb returns a positive, plausible integer
    try:
        m = free_mb()
        ok["free_mb() returns a positive int"] = isinstance(m, int) and m > 0
    except Exception as e:
        ok["free_mb() returns a positive int"] = False
        print("  free_mb error:", e)
    # need=0 fires immediately and returns the command's code (here 7), without sleeping
    fired = {}
    rc = gate(0, 1, 0.01, False, ["x"], _now=lambda: 0.0,
              _sleep=lambda s: ok.__setitem__("did NOT sleep when it should fire", False),
              _free=lambda: 500, _run=lambda c: (fired.__setitem__("ran", True), 7)[1])
    ok["fires when need is met (rc passthrough == 7)"] = (rc == 7 and fired.get("ran") is True)
    ok.setdefault("did NOT sleep when it should fire", True)
    # huge need with a zero budget DEFERS: returns 0 and never runs the command
    ran2 = {"ran": False}
    t = {"v": 0.0}

    def clock():  # advance past the deadline after the first look
        t["v"] += 100.0
        return t["v"]
    rc2 = gate(10**9, 0.0, 0.01, False, ["x"], _now=clock, _sleep=lambda s: None,
               _free=lambda: 500, _run=lambda c: ran2.__setitem__("ran", True) or 0)
    ok["defers when need is NOT met (rc 0, command NOT run)"] = (rc2 == 0 and ran2["ran"] is False)
    # require_pen_free blocks firing even with memory, when pen is held
    ran3 = {"ran": False}
    rc3 = gate(0, 0.0, 0.01, True, ["x"], _now=clock, _sleep=lambda s: None,
               _free=lambda: 500, _pen=lambda: False,
               _run=lambda c: ran3.__setitem__("ran", True) or 0)
    ok["pen-gate blocks firing while pen held (command NOT run)"] = (ran3["ran"] is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Run a command only when free RAM (and optionally the pen) allows.")
    p.add_argument("--need-mb", type=int, default=1000, help="free MB required before firing (default 1000)")
    p.add_argument("--budget-min", type=float, default=60.0, help="minutes to wait before deferring (default 60)")
    p.add_argument("--interval-sec", type=float, default=120.0, help="seconds between checks (default 120)")
    p.add_argument("--require-pen-free", action="store_true", help="also wait for tv_core.writer to report NONE")
    p.add_argument("--selftest", action="store_true", help="run internal self-checks and exit")
    p.add_argument("cmd", nargs=argparse.REMAINDER, help="-- then the command to run")
    a = p.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    cmd = a.cmd[1:] if (a.cmd and a.cmd[0] == "--") else a.cmd
    if not cmd:
        p.error("no command given; put it after --, e.g. mem_gate.py --need-mb 1000 -- python run.py")
    return gate(a.need_mb, a.budget_min, a.interval_sec, a.require_pen_free, cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
