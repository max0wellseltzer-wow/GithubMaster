"""Lists card files that have gone untouched: no commit in the last N days, with their days idle.

    python -S -B .claude/hooks/nap_stale.py [--days 30] [--dir cards]
    python nap_stale.py --selftest

Why: a card that nobody has touched for a month is either done or forgotten, and nothing in the repo says which
(card 278, grafted from sleep.cards and graveyard-open-item-idle-days: the skill counts idle days of open items,
this counts them for cards). It asks git for each tracked .md file under a folder named --dir (default "cards")
with `git log -1 --format=%ct -- <path>`, and prints those older than --days, oldest first, as "<days> <path>".
Silent: prints nothing when every card has a commit inside the window. Writes nothing; no model, no network.
Cost every session: 0 at start; on demand only (SessionEnd may run it, which this file does not wire).
Measured: not measured.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

DAY = 86400


def git_text(top: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return done.stdout if done.returncode == 0 else ""


def card_paths(top: Path, folder: str) -> list:
    """Tracked .md files with a path part equal to the folder name."""
    listed = git_text(top, "ls-files", "-z").split("\0")
    return [p for p in listed if p.endswith(".md") and folder in Path(p).parent.parts]


def last_commit_time(top: Path, path: str) -> int:
    """Unix time of the newest commit touching the path; 0 when none does."""
    text = git_text(top, "log", "-1", "--format=%ct", "--", path).strip()
    return int(text) if text.isdigit() else 0


def last_commit_times(top: Path, paths: list) -> dict:
    """{path: unix time of the newest commit touching it} for every path, from ONE walk of the history (newest first,
    so a path's first sighting is its newest commit); a path no commit touches is left out. One `git log -1` per card
    was 239 processes and 2.3 s in GithubMaster's SessionEnd (2026-12-23)."""
    if not paths:
        return {}
    text = git_text(top, "log", "--no-renames", "--format=%x01%ct", "--name-only", "-z", "--", *paths)
    want, times, when = set(paths), {}, 0
    for part in text.split("\0"):
        for line in part.split("\n"):
            line = line.strip("\n")
            if line.startswith("\x01"):
                when = int(line[1:]) if line[1:].isdigit() else 0
            elif line in want and line not in times:
                times[line] = when
    return times


def stale(top: Path, days: int, folder: str = "cards", now: float | None = None) -> list:
    """(idle days, path) for each card whose last commit is older than `days`, oldest first."""
    now = time.time() if now is None else now
    found = []
    paths = card_paths(top, folder)
    times = last_commit_times(top, paths)
    for path in paths:
        when = times.get(path, 0)
        idle = int((now - when) // DAY) if when else 10**6
        if idle >= days:
            found.append((idle, path))
    return sorted(found, reverse=True)


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # a throwaway repo takes no config of the machine
    import tempfile
    top = Path(tempfile.mkdtemp())
    env_old = dict(os.environ, GIT_AUTHOR_DATE="2000-01-01T00:00:00", GIT_COMMITTER_DATE="2000-01-01T00:00:00")
    bad = []
    subprocess.run(["git", "-C", str(top), "init", "-q"], check=True)
    for args in (["config", "user.email", "t@t"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", "-C", str(top), *args], check=True)
    (top / "cards").mkdir()
    (top / "cards" / "old.md").write_text("old\n", encoding="utf-8")
    (top / "notes").mkdir()
    (top / "notes" / "x.md").write_text("not a card\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(top), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(top), "commit", "-q", "-m", "old"], check=True, env=env_old)
    (top / "cards" / "new.md").write_text("new\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(top), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(top), "commit", "-q", "-m", "new"], check=True)
    now = time.time()
    got = stale(top, 30, now=now)
    bad += [f"stale list was {got}, not the old card alone"] * ([p for _, p in got] != ["cards/old.md"])
    bad += ["idle days were not counted"] * (not got or got[0][0] < 9000)
    bad += ["a card outside the folder was listed"] * any("notes" in p for _, p in got)
    bad += ["silent case printed a card"] * (stale(top, 10**8, now=now) != [])
    for item in bad:
        print("  " + item)
    print("NAP.STALE FAILED" if bad else "NAP.STALE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    parser = argparse.ArgumentParser(description="List card files idle for N days.")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--dir", default="cards")
    opts = parser.parse_args()
    for idle, path in stale(Path.cwd(), opts.days, opts.dir):
        print(f"{idle} {path}")
