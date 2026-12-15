"""A new session is shown the 6 files modified last in the checkout, and how long ago: where you left off.

    SessionStart hook (startup, clear):  python -S -B .claude/hooks/recent_files.py
    python recent_files.py --selftest

Tracked and untracked files count; .git, node_modules, graphify-out, __pycache__ and scratch/out are skipped.
One short block, nothing when the checkout holds no files.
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


def ago(secs: float) -> str:
    for unit, size in (("d", 86400), ("h", 3600), ("min", 60)):
        if secs >= size:
            return f"{int(secs // size)}{unit} ago"
    return "just now"


def newest(top: Path) -> list:
    found = []
    for here, dirs, names in os.walk(top):
        rel = Path(here).relative_to(top).as_posix()
        dirs[:] = [d for d in dirs if d not in SKIP and f"{rel}/{d}".lstrip("./") != "scratch/out"]
        for name in names:
            try:
                found.append((os.stat(os.path.join(here, name)).st_mtime, (Path(rel) / name).as_posix()))
            except OSError:
                pass
    return sorted(found, reverse=True)[:SHOWN]


def reply(ev: dict) -> dict | None:
    top, now = kit.root(ev), time.time()
    rows = newest(top)
    if not rows:
        return None
    lines = ["[recent] where you left off, last modified:"] + [f"  {ago(now - t)}  {f}" for t, f in rows]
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
    return kit.report("RECENT FILES", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
