"""rest: this repo's own history, replayed. A check that runs on a file every time a commit changes it, against a
check that waits until the file has rested (no change for a while) and then runs once. Real data: `git log` of
the repo this file sits in. Each file is counted on its own; a check that covers many files at once is not what
is counted here. A commit with no parent in this clone (the first commit, or the edge of a shallow clone) shows
the whole tree as changed, so it is left out: on 2026-12-10, 16 of the 600 were such edges and added 9,000
files each to both counts. What is counted: checks run."""
from __future__ import annotations

import subprocess
from pathlib import Path

KIND = "replay of real data"
DIAL = "spacing"
BET = ("Checking a file only once it has rested 30 minutes runs fewer than half the checks of checking at every "
       "commit, over this repo's last 600 commits.")
MEANS = ("A check run once a thing has stopped changing runs less often than one run after every change; "
         "the price is hearing of a fault later, so it suits checks whose answer can wait.")

ROOT = Path(__file__).resolve().parents[3]
SAMPLE = {"a.py": [0, 60, 200, 9000], "b.py": [100, 4000, 4100], "c.md": [50]}      # used where there is no history


def changes(commits: int = 600, said: str | None = None) -> dict:
    """file -> the times (seconds) of the commits that changed it, from git (or from `said`, a log in the same
    form); {} when git has nothing to say. A commit with no parent is skipped."""
    try:
        said = said if said is not None else subprocess.run(
            ["git", "log", "--no-merges", f"-n{commits}", "--name-only", "--format=@%ct %P"], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    when, seen = None, {}
    for line in said.splitlines():
        if line.startswith("@"):
            stamp, _, parents = line[1:].partition(" ")
            when = int(stamp or 0) if parents.strip() else None
        elif line.strip() and when is not None:
            seen.setdefault(line.strip(), []).append(when)
    return seen


def checks(seen: dict, quiet: float) -> int:
    """Checks run when a file is checked only after `quiet` seconds without a change (0: at every change)."""
    total = 0
    for times in seen.values():
        times = sorted(times)
        total += 1 + sum(later - earlier > quiet for earlier, later in zip(times, times[1:])) if quiet else len(times)
    return total


def model(quick: bool = False) -> dict:
    seen = changes()
    real = len(seen) >= 20
    seen = seen if real else SAMPLE
    again = {name: times for name, times in seen.items() if len(times) > 1}
    waits = (("at every commit", 0), ("after 5 minutes of rest", 300), ("after 30 minutes of rest", 1800),
             ("after 2 hours of rest", 7200), ("after a day of rest", 86400))
    return {"urgent": checks(seen, 0), "gentle": checks(seen, 1800),
            "unit": "checks run" + (f" over {len(seen)} files in the last 600 commits" if real else " (built-in sample: no git history here)"),
            "price": "a fault is seen at least 30 minutes later, and later still while the file keeps changing",
            "edge": "the saving comes only from files changed again soon; a file changed once is checked once either way",
            "rows": [(name, str(checks(seen, quiet))) for name, quiet in waits] +
                    [(f"the {len(again)} files changed more than once, {name}", str(checks(again, quiet))) for name, quiet in waits]}
