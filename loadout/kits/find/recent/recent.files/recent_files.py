"""A new session is shown the 6 files modified last in the checkout, and how long ago: where you left off.

    SessionStart hook (startup, clear):  python -S -B .claude/hooks/recent_files.py
    python recent_files.py --selftest

Tracked and untracked files count; .git, node_modules, graphify-out, __pycache__ and scratch/out are skipped.
Then one line: the files in 2 or more of the last 10 commits (git log), most first, 6 at most; none without them.
Why: the primordial soup's every seed converged on streak>=2 (8x likelier to be fixed next); on this repo's 2,195
commits such a file is in the next commit 8.7% of the time, a file in 1 of the 10 0.5% (19x).
One short block, nothing when the checkout holds no files. Cost: one git log of 10 commits at start.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SKIP = {".git", "node_modules", "graphify-out", "__pycache__"}
SHOWN = 6
MOST = 20_000               # files looked at: a session started in a home folder walked the whole disk before its first word
WINDOW = 10                 # commits: a file in 2+ of them changed next 19x as often as one in 1 (this repo, 2,195 commits)


def ago(secs: float) -> str:
    for unit, size in (("d", 86400), ("h", 3600), ("min", 60)):
        if secs >= size:
            return f"{int(secs // size)}{unit} ago"
    return "just now"


def newest(top: Path) -> list:
    """The files changed last among the first MOST in the tree, folder by folder in name order (the native twin's order)."""
    found, left = [], MOST
    for here, dirs, names in os.walk(top):
        rel = Path(here).relative_to(top).as_posix()
        dirs[:] = sorted(d for d in dirs if d not in SKIP and f"{rel}/{d}".lstrip("./") != "scratch/out")
        for name in sorted(names)[:left]:
            try:
                found.append((os.stat(os.path.join(here, name)).st_mtime, (Path(rel) / name).as_posix()))
            except OSError:
                pass
        left -= min(left, len(names))
        if not left:
            break
    return sorted(found, reverse=True)[:SHOWN]


def hot_files(top: Path) -> list:
    """(count, path) of files in 2 or more of the last WINDOW commits, most first: the soup's streak>=2 gene."""
    log = kit.git(top, "log", f"-{WINDOW}", "--name-only", "--format=format:")
    seen: dict[str, int] = {}
    for name in (x.strip() for x in log.splitlines()):
        if name and (top / name).is_file():                 # a file since deleted is no lead
            seen[name] = seen.get(name, 0) + 1
    return sorted(((n, f) for f, n in seen.items() if n >= 2), key=lambda x: (-x[0], x[1]))[:SHOWN]


def reply(ev: dict) -> dict | None:
    top, now = kit.root(ev), time.time()
    rows = newest(top)
    if not rows:
        return None
    lines = ["[recent] where you left off, last modified:"] + [f"  {ago(now - t)}  {f}" for t, f in rows]
    hot = hot_files(top)
    if hot:
        lines.append(f"[recent] in 2+ of the last {WINDOW} commits (likeliest to change next): "
                     + ", ".join(f"{f} ({n})" for n, f in hot))
    return kit.context("SessionStart", "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    for name in ("a.py", "node_modules/x.js", "scratch/out/o.txt", "pkg/__pycache__/c.pyc", "pkg/b.py"):
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text("x\n", encoding="utf-8")
    os.utime(top / "a.py", (time.time() - 7200,) * 2)
    said = reply({"hook_event_name": "SessionStart", "cwd": str(top)})
    text = (said or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad = ["a.py or its age missing"] * ("a.py" not in text or "2h ago" not in text)
    bad += ["skipped path listed"] * any(s in text for s in ("node_modules", "scratch/out", "__pycache__", ".git/"))
    bad += ["pkg/b.py missing"] * ("pkg/b.py" not in text)
    empty = Path(__import__("tempfile").mkdtemp())
    bad += ["spoke in empty folder"] * (reply({"cwd": str(empty)}) is not None)
    # the age words at their edges, and six files shown, no more
    for secs, want in ((59, "just now"), (60, "1min ago"), (3599, "59min ago"), (3600, "1h ago"), (86399, "23h ago"), (86400, "1d ago")):
        bad += [f"ago({secs}) is {ago(secs)!r}, not {want!r}"] * (ago(secs) != want)
    many = kit.sandbox()
    for n in range(9):
        (many / f"f{n}.txt").write_text("x\n", encoding="utf-8")
        os.utime(many / f"f{n}.txt", (time.time() - 100 * n,) * 2)
    shown = reply({"cwd": str(many)})["hookSpecificOutput"]["additionalContext"].splitlines()[1:]
    bad += [f"{len(shown)} files shown, not 6"] * (len(shown) != 6)
    bad += ["the newest file was not first"] * (not shown[0].endswith("f0.txt"))
    global MOST
    MOST, kept = 4, MOST
    capped = [name for _, name in newest(many)]
    MOST = kept
    bad += [f"the walk looked past its limit: {capped}"] * (sorted(capped) != ["README.md", "f0.txt", "f1.txt", "f2.txt"])
    hot = kit.sandbox()
    for n, names in enumerate((["hot.py", "a.txt"], ["b.txt"], ["hot.py", "c.txt"], ["hot.py"])):
        for name in names:
            (hot / name).write_text(f"{n}\n", encoding="utf-8")
        kit.git(hot, "add", ".")
        kit.git(hot, "commit", "-q", "--no-verify", "-m", f"c{n}")
    text = reply({"cwd": str(hot)})["hookSpecificOutput"]["additionalContext"]
    line = next((x for x in text.splitlines() if "of the last" in x), "")
    bad += ["a file in 3 of the last commits was not named hot"] * ("hot.py (3)" not in line)
    bad += ["a file in one commit was named hot"] * any(x in line for x in ("a.txt", "b.txt", "c.txt", "README"))
    bad += ["a hot line shown with no history"] * ("of the last" in reply({"cwd": str(many)})["hookSpecificOutput"]["additionalContext"])
    return kit.report("RECENT FILES", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
