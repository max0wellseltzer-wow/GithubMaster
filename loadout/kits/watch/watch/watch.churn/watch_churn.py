"""Hotspots: the files changed in most commits lately times their size, plus the git-history helpers the other watch tools share.

    python .claude/hooks/watch_churn.py [repo] [--days 90]      top 15 files: commits x current lines
    python watch_churn.py --selftest

Shared by watch.age, watch.rhythm, watch.timeline, watch.authors, watch.reverts and watch.retro, which copy
this file beside themselves: history() parses git log once, sample() picks the biggest files, blame() reads
who wrote each line and when, put() makes a dated commit for selftests, cli() reads the tool's arguments.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402

TOP = 15


def history(top, days=None, limit=None) -> list:
    """Commits newest first: {sha, when (epoch), iso (author time, local to the author), author, subject, body, files}."""
    args = ["log", "--name-only", "--format=%x01%H%x02%ct%x02%aI%x02%an%x02%s%x02%b%x02"]
    args += [f"--since={days}.days"] * bool(days) + [f"-{limit}"] * bool(limit)
    found = []
    for rec in kit.git(top, *args).split("\x01")[1:]:
        sha, when, iso, who, subject, body, rest = rec.split("\x02", 6)
        found.append({"sha": sha, "when": int(when), "iso": iso, "author": who, "subject": subject,
                      "body": body, "files": [f for f in rest.splitlines() if f.strip()]})
    return found


def cli(days=None):
    """(checkout, days) from the command line: `[repo] [--days N]`."""
    ask = argparse.ArgumentParser()
    ask.add_argument("repo", nargs="?", default=".")
    if days:
        ask.add_argument("--days", type=int, default=days)
    got = ask.parse_args()
    return kit.root({"cwd": got.repo}), getattr(got, "days", None)


def count(top, rel) -> int:
    try:
        data = (Path(top) / rel).read_bytes()
    except OSError:
        return 0
    return 0 if b"\0" in data[:4000] else data.count(b"\n")


def sample(top, most=40) -> list:
    """The tracked text files with most lines, biggest first."""
    sized = sorted(((count(top, f), f) for f in kit.git(top, "ls-files").splitlines()), reverse=True)
    return [f for n, f in sized[:most] if n]


def blame(top, rel) -> list:
    """[(author, epoch)] for each current line of a file."""
    found, who = [], ""
    for row in kit.git(top, "blame", "--line-porcelain", "--", rel).splitlines():
        if row.startswith("author "):
            who = row[7:]
        elif row.startswith("author-time "):
            found.append((who, int(row[12:])))
    return found


def put(top, rel, text, msg, date=None, who=None) -> None:
    """Selftest helper: write a file and commit it, optionally dated ISO and by `who`."""
    given = {**({"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date} if date else {}),
             **({"GIT_AUTHOR_NAME": who} if who else {})}
    (Path(top) / rel).parent.mkdir(parents=True, exist_ok=True)
    (Path(top) / rel).write_text(text, encoding="utf-8")
    kit.git(top, "add", rel)
    kit.git(top, "commit", "-q", "--no-verify", "-m", msg, given=given)


def table(top, days) -> str:
    seen = Counter(f for c in history(top, days) for f in c["files"])
    rows = sorted(((n * count(top, f), n, count(top, f), f) for f, n in seen.items() if count(top, f)), reverse=True)
    out = [f"[watch.churn] hotspots, last {days} days: commits x lines"]
    out += [f"  {n:3d} x {size:5d} = {score:6d}  {f}" for score, n, size, f in rows[:TOP]]
    if not rows:
        return "\n".join(out + ["  no changed files"])
    # a file touched again within the last 10 commits is the best guess at the next one touched
    # (primordial soup 2026-12-14: on held-out GithubMaster history this beat plain size 8x)
    again = Counter(f for c in history(top, limit=10) for f in set(c["files"]))
    hot = [(n, f) for f, n in again.most_common(TOP) if n >= 2 and count(top, f)]
    out += ["", "[watch.churn] re-edited: in 2+ of the last 10 commits (likely next to change)"]
    out += [f"  {n:3d} of 10  {f}" for n, f in hot] or ["  none"]
    return "\n".join(out)


def selftest() -> int:
    top = kit.sandbox()
    for i in range(3):
        put(top, "hot.py", "x\n" * (10 + i), f"hot {i}")
    put(top, "cold.py", "y\n", "cold")
    put(top, "big.py", "z\n" * 50, "big", date="2030-01-01T12:00:00")
    text = table(top, 30)
    rows = [r for r in text.splitlines() if ".py" in r]
    bad = ["hotspot not first"] * (not rows or "big.py" not in rows[0])
    bad += ["commit count wrong"] * ("  3 x    12" not in text)
    bad += ["re-edited list missed hot.py"] * ("re-edited" not in text or "hot.py" not in text.split("re-edited")[1])
    bad += ["re-edited list named cold.py"] * ("cold.py" in text.split("re-edited")[-1])
    bad += ["history lost the subject"] * (history(top, limit=1)[0]["subject"] != "big" or len(history(top)) != 6)
    bad += ["sample missed the biggest"] * (sample(top, 1) != ["big.py"])
    bad += ["blame wrong"] * (len(blame(top, "big.py")) != 50)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_churn.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_churn.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH CHURN", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(table(*cli(90)))
