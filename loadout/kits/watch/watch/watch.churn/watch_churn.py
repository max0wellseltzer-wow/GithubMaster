"""Hotspots: the files changed in most commits lately times their size, plus the git-history helpers the other watch tools share.

    python .claude/hooks/watch_churn.py [repo] [--days 90]      top 15 files: commits x current lines,
                                                               and the files re-edited in the last 10 commits
    python watch_churn.py --selftest

Shared by watch.age, watch.rhythm, watch.timeline, watch.authors, watch.reverts and watch.retro, which copy
this file beside themselves: history() parses git log once, sample() picks the biggest files, blame() reads
who wrote each line and when, put() makes a dated commit for selftests, cli() reads the tool's arguments.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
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


def reedited(top, last=10, least=2) -> list:
    """[(commits, file)]: files still here that are in `least` or more of the last `last` commits that changed files
    (merges list none and do not count), most first. What it predicts: the file is edited again soon (held out on
    GithubMaster's newer history, about 7x the rate of other files). It says little about bugs: among files edited
    again, the next touch is a fix only 1.35x more often (primordial-soup/judging/, two skeptics, 2026-12-14)."""
    real = [c for c in history(top, limit=last * 3) if c["files"]][:last]
    again = Counter(f for c in real for f in set(c["files"]))
    return [(n, f) for f, n in again.most_common() if n >= least and count(top, f)][:TOP]


def table(top, days) -> str:
    seen = Counter(f for c in history(top, days) for f in c["files"])
    rows = sorted(((n * count(top, f), n, count(top, f), f) for f, n in seen.items() if count(top, f)), reverse=True)
    # no relative-churn column (Nagappan & Ball 2005): on GithubMaster's last 400 commits, held out, it ranked files
    # later fixed in reverse (AUC 0.30-0.38 in two independent scripts) because dividing by size flips size, and size
    # alone ranks best (0.83; absolute churn 0.74). primordial-soup/tasks55/wonders.md item 5, judging/
    out = [f"[watch.churn] hotspots, last {days} days: commits x lines"]
    out += [f"  {n:3d} x {size:5d} = {score:6d}  {f}" for score, n, size, f in rows[:TOP]]
    if not rows:
        return "\n".join(out + ["  no changed files"])
    hot = reedited(top)
    out += ["", "[watch.churn] re-edited: in 2+ of the last 10 commits (likely to be edited again)"]
    out += [f"  {n:3d} of 10  {f}" for n, f in hot] or ["  none"]
    return "\n".join(out)


def selftest() -> int:
    top = kit.sandbox()
    for i in range(3):
        put(top, "hot.py", "x\n" * (10 + i), f"hot {i}")
    put(top, "cold.py", "y\n", "cold")
    put(top, "flip.py", "a\n" * 4, "flip")
    put(top, "flip.py", "b\n" * 4, "flop")
    put(top, "big.py", "z\n" * 50, "big", date="2030-01-01T12:00:00")
    text = table(top, 30)
    rows = [r for r in text.splitlines() if ".py" in r]
    bad = ["hotspot not first"] * (not rows or "big.py" not in rows[0])
    bad += ["commit count wrong"] * ("  3 x    12" not in text)
    bad += ["re-edited list missed hot.py"] * ("re-edited" not in text or "hot.py" not in text.split("re-edited")[1])
    bad += ["re-edited list named cold.py"] * ("cold.py" in text.split("re-edited")[-1])
    bad += ["reedited wrong"] * (reedited(top) != [(3, "hot.py"), (2, "flip.py")] or reedited(top, least=4) != [])
    bad += ["history lost the subject"] * (history(top, limit=1)[0]["subject"] != "big" or len(history(top)) != 8)
    bad += ["sample missed the biggest"] * (sample(top, 1) != ["big.py"])
    bad += ["blame wrong"] * (len(blame(top, "big.py")) != 50)
    for i in range(6):                             # merges and empty commits change no file: they are not the window
        kit.git(top, "commit", "-q", "--allow-empty", "--no-verify", "-m", f"empty {i}")
    bad += ["empty commits pushed files out of re-edited"] * (reedited(top)[:1] != [(3, "hot.py")])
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
