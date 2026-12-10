"""rest: this repo's own history, replayed. A check that runs on a file every time a commit changes it, against a
check that waits until the file has rested (no change for a while) and then runs once. Real data: `git log` of
the repo this file sits in. Each file is counted on its own; a check that covers many files at once would save
less. What is counted: checks run."""
from __future__ import annotations

import subprocess
from pathlib import Path

KIND = "replay of real data"
DIAL = "spacing"
BET = ("Checking a file only once it has rested 30 minutes runs fewer than half the checks of checking at every "
       "commit, over this repo's last 600 commits.")
MEANS = "Check a thing once it has stopped changing, not after every change to it."

ROOT = Path(__file__).resolve().parents[3]
SAMPLE = {"a.py": [0, 60, 200, 9000], "b.py": [100, 4000, 4100], "c.md": [50]}      # used where there is no history


def changes(commits: int = 600) -> dict:
    """file -> the times (seconds) of the commits that changed it, from git; {} when git has nothing to say."""
    try:
        said = subprocess.run(["git", "log", "--no-merges", f"-n{commits}", "--name-only", "--format=@%ct"], cwd=ROOT,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    when, seen = 0, {}
    for line in said.splitlines():
        if line.startswith("@"):
            when = int(line[1:] or 0)
        elif line.strip():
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
    waits = (("at every commit", 0), ("after 5 minutes of rest", 300), ("after 30 minutes of rest", 1800),
             ("after 2 hours of rest", 7200), ("after a day of rest", 86400))
    return {"urgent": checks(seen, 0), "gentle": checks(seen, 1800),
            "unit": "checks run" + (f" over {len(seen)} files in the last 600 commits" if real else " (built-in sample: no git history here)"),
            "price": "a fault is seen up to 30 minutes later",
            "edge": "the saving comes only from files changed again soon; a file changed once is checked once either way",
            "rows": [(name, str(checks(seen, quiet))) for name, quiet in waits]}
