"""nap.gitgc: at session end, runs `git maintenance run --auto` in the background, but only when RAM is free and the
repo has piled up loose objects.

    SessionEnd hook:  python -S -B .claude/hooks/nap_gitgc.py --hook     starts the job detached, or does nothing
    python nap_gitgc.py --selftest

Card 271, bred from sleep.runner x idle-load-sweeper (mediant: upkeep only when idle time and idle memory are both
free). Free memory is MemAvailable from /proc/meminfo and must be above 30% of MemTotal; loose objects come from
`git count-objects -v` and must be over 500. The job is detached (its own session, no output) so the session
ends at once. Silent: the hook never answers. Cost every session: 0 bytes at start; one hook run at session end.
Measured: not measured.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MIN_FREE_PCT, MIN_LOOSE = 30.0, 500


def free_pct(meminfo: str) -> float:
    """MemAvailable as a percent of MemTotal, 0 when /proc/meminfo does not say."""
    seen = {}
    for line in meminfo.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] in ("MemTotal:", "MemAvailable:"):
            seen[parts[0]] = float(parts[1])
    total = seen.get("MemTotal:", 0.0)
    return 100.0 * seen.get("MemAvailable:", 0.0) / total if total else 0.0


def should_run(free: float, loose: int) -> bool:
    return free > MIN_FREE_PCT and loose > MIN_LOOSE


def loose_count(top: Path) -> int:
    for line in kit.git(top, "count-objects", "-v").splitlines():
        if line.startswith("count:"):
            return int(line.split()[1])
    return 0


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionEnd":
        return None
    top = kit.root(ev)
    try:
        meminfo = Path("/proc/meminfo").read_text(encoding="utf-8")
    except OSError:
        return None
    if not should_run(free_pct(meminfo), loose_count(top)):
        return None
    subprocess.Popen(["git", "maintenance", "run", "--auto"], cwd=str(top), stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return None


def selftest() -> int:
    bad = []
    info = "MemTotal:       1000 kB\nMemAvailable:    400 kB\n"
    bad += [f"free was {free_pct(info)}, not 40"] * (abs(free_pct(info) - 40.0) > 0.01)
    bad += ["no meminfo should read as 0 free"] * (free_pct("") != 0.0)
    bad += ["ran with 40% free and 600 loose"] * (not should_run(40.0, 600))
    bad += ["ran with 20% free"] * should_run(20.0, 600)
    bad += ["ran with 100 loose objects"] * should_run(90.0, 100)
    top = kit.sandbox()
    quiet = {"hook_event_name": "SessionEnd", "cwd": str(top)}
    bad += ["a repo with few loose objects spoke"] * (reply(quiet) is not None)
    return kit.report("nap.gitgc", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
