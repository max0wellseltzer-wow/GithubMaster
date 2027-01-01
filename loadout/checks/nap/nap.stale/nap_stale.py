"""Lists card files that have gone untouched: no commit in the last N days, with their days idle.

    python -S -B .claude/hooks/nap_stale.py [--days 30] [--dir cards]
    python nap_stale.py --selftest

Why: a card that nobody has touched for a month is either done or forgotten, and nothing in the repo says which
(card 278, grafted from sleep.cards and graveyard-open-item-idle-days: the skill counts idle days of open items,
this counts them for cards). It asks git for each tracked .md file under a folder named --dir (default "cards")
with `git log -1 --format=%ct -- <path>`, and prints those older than --days, oldest first, as "<days> <path>".
Silent: prints nothing when every card has a commit inside the window; a shallow clone too short to tell says so.
Writes one file, the cards' last commit times by HEAD, in the git folder (TIMES), so the next run reads only the
commits since; no model, no network.
Cost every session: 0 at start; on demand only (SessionEnd may run it, which this file does not wire).
Measured: not measured.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

DAY = 86400
TIMES = "nap-stale.json"     # in the git folder: {"head", "folder", "times": {card: unix time}}, read by remembered_times()


def git_text(top: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return done.stdout if done.returncode == 0 else ""


def card_paths(top: Path, folder: str) -> list:
    """Tracked .md files with a path part equal to the folder name."""
    listed = git_text(top, "ls-files", "-z").split("\0")
    return [p for p in listed if p.endswith(".md") and folder in p.split("/")[:-1]]     # git's names use /: no Path per file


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
    return newest(git_text(top, "log", "--no-renames", "--cc", "--format=%x01%ct", "--name-only", "-z", "--", *paths), paths)


def newest(text: str, paths: list) -> dict:
    """{path: time of its first sighting} in a `git log --format=%x01%ct --name-only -z` walk, newest commit first."""
    want, times, when = set(paths), {}, 0
    for part in text.split("\0"):
        for line in part.split("\n"):
            line = line.strip("\n")
            if line.startswith("\x01"):
                when = int(line[1:]) if line[1:].isdigit() else 0
            elif line in want and line not in times:
                times[line] = when
    return times


def remembered_times(top: Path, paths: list, folder: str = "cards") -> dict:
    """last_commit_times(), kept by HEAD in the git folder: a later HEAD that descends from the kept one walks only the
    commits since and takes their times over the kept ones. One walk of the whole history grows with it: at 3,971
    commits it was 1.5 of the 3.8 s GithubMaster's SessionEnd took, and the speed proof failed (2026-12-31)."""
    head, common = (git_text(top, "rev-parse", "HEAD", "--git-common-dir").split("\n") + ["", ""])[:2]
    if not head or not common or not paths:
        return last_commit_times(top, paths)
    place = (top / common.strip()).resolve() / TIMES
    try:
        held = json.loads(place.read_text(encoding="utf-8"))
        was, kept = str(held["head"]), dict(held["times"]) if held.get("folder") == folder else {}
    except (OSError, ValueError, KeyError, TypeError):
        was, kept = "", {}
    if kept and was == head:
        times = kept
    elif kept and was and subprocess.run(["git", "-C", str(top), "merge-base", "--is-ancestor", was, head], capture_output=True).returncode == 0:
        text = git_text(top, "log", "--no-renames", "--cc", "--format=%x01%ct", "--name-only", "-z", f"{was}..{head}", "--", *paths)
        times = {**kept, **{path: max(when, kept.get(path, 0)) for path, when in newest(text, paths).items()}}   # a side branch's old commit is no newer time
    else:
        times = last_commit_times(top, paths)
    try:
        place.with_name(TIMES + ".tmp").write_text(json.dumps({"head": head, "folder": folder, "times": times}), encoding="utf-8")
        os.replace(place.with_name(TIMES + ".tmp"), place)
    except OSError:
        pass                                         # not kept: the next run walks the whole history again
    return {path: when for path, when in times.items() if path in set(paths)}


def stale(top: Path, days: int, folder: str = "cards", now: float | None = None) -> list:
    """(idle days, path) for each card whose last commit is older than `days`, oldest first."""
    now = time.time() if now is None else now
    found = []
    paths = card_paths(top, folder)
    times = remembered_times(top, paths, folder)
    for path in paths:
        when = times.get(path, 0)
        idle = int((now - when) // DAY) if when else 10**6
        if idle >= days:
            found.append((idle, path))
    return sorted(found, reverse=True)


def cut_off(top: Path, days: int, folder: str = "cards", now: float | None = None) -> str:
    """One line when a shallow clone's history begins inside the window: every card then looks as new as its first
    commit here, so an empty list would mean nothing. "" in a whole clone, and where there are no cards."""
    if git_text(top, "rev-parse", "--is-shallow-repository").strip() != "true" or not card_paths(top, folder):
        return ""
    times = [int(t) for t in git_text(top, "log", "--format=%ct").split() if t.isdigit()]
    since = ((time.time() if now is None else now) - min(times, default=0)) / DAY
    return "" if since >= days else (f"not known: this clone holds only the last {len(times)} commit{'s' * (len(times) != 1)} "
                                     "(`git fetch --unshallow` brings the rest)")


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
    # a merge that changes a card against both parents counts, as `git log -1 -- path` counts it (--cc)
    git = lambda *a, env=None: subprocess.run(["git", "-C", str(top), *a], check=True, capture_output=True, env=env)
    base = subprocess.run(["git", "-C", str(top), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    git("checkout", "-q", "-b", "side")
    (top / "cards" / "old.md").write_text("side\n", encoding="utf-8")
    git("commit", "-q", "-am", "side", env=env_old)
    git("checkout", "-q", base)
    (top / "cards" / "old.md").write_text("main\n", encoding="utf-8")
    git("commit", "-q", "-am", "main", env=env_old)
    subprocess.run(["git", "-C", str(top), "merge", "-q", "side"], capture_output=True, env=env_old)
    (top / "cards" / "old.md").write_text("both\n", encoding="utf-8")
    git("commit", "-q", "-am", "merged")
    paths = card_paths(top, "cards")
    walk = last_commit_times(top, paths)
    bad += [f"one walk {walk} is not each card's own `git log -1`"] * any(walk.get(p, 0) != last_commit_time(top, p) for p in paths)
    first = remembered_times(top, paths)
    (top / "cards" / "new.md").write_text("newer\n", encoding="utf-8")
    git("commit", "-q", "-am", "newer", env=dict(os.environ, GIT_AUTHOR_DATE="2030-01-01T00:00:00", GIT_COMMITTER_DATE="2030-01-01T00:00:00"))
    later, again = remembered_times(top, paths), last_commit_times(top, paths)
    bad += [f"kept times {first} are not one walk's {walk}"] * (first != walk)
    bad += [f"kept times after a new commit {later} are not a whole walk's {again}"] * (later != again or later == first)
    bad += ["the kept times were not written in the git folder"] * (not (top / ".git" / TIMES).is_file())
    # a side branch with an older commit to a card, merged keeping the newer card: the kept time stays the newer one
    git("checkout", "-q", "-b", "late", "HEAD~1")
    (top / "cards" / "new.md").write_text("late side\n", encoding="utf-8")
    (top / "cards" / "c.md").write_text("c\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "late side", env=dict(os.environ, GIT_AUTHOR_DATE="2001-01-01T00:00:00", GIT_COMMITTER_DATE="2001-01-01T00:00:00"))
    git("checkout", "-q", base)
    subprocess.run(["git", "-C", str(top), "merge", "-q", "late"], capture_output=True)
    (top / "cards" / "new.md").write_text("newer\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "merged late")
    paths = card_paths(top, "cards")
    merged, whole = remembered_times(top, paths), last_commit_times(top, paths)
    bad += [f"kept times after a merged side branch {merged} are not a whole walk's {whole}"] * (merged != whole or "cards/c.md" not in merged)
    bad += ["a whole history was called cut off"] * bool(cut_off(top, 30))
    short = Path(tempfile.mkdtemp()) / "short"
    subprocess.run(["git", "clone", "-q", "--depth", "1", top.as_uri(), str(short)], check=True, capture_output=True)
    bad += ["a one-commit clone, where every card looks new, said nothing"] * ("1 commit" not in cut_off(short, 30))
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
    found = stale(Path.cwd(), opts.days, opts.dir)
    for idle, path in found:
        print(f"{idle} {path}")
    if not found and cut_off(Path.cwd(), opts.days, opts.dir):
        print(cut_off(Path.cwd(), opts.days, opts.dir))
