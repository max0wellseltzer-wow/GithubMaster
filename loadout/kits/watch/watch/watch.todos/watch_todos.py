"""A new session is told which TODO, FIXME, XXX or HACK lines the last 10 commits added.

    SessionStart hook (startup|clear):  python -S -B .claude/hooks/watch_todos.py
    python watch_todos.py --selftest

Only added lines count (a removed TODO is good news). At most 8 are shown, with file and commit. Silent when
there are none. added() is shared: watch.retro uses it for the week's new TODO lines.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
SHOWN = 8


def added(top, *spec) -> list:
    """[(commit, file, text)] for each added line with a marker, in the commits `git log <spec>` names."""
    found, sha, rel = [], "", ""
    for row in kit.git(top, "log", "-p", "--no-color", "--format=%x01%h", *spec).splitlines():
        if row.startswith("\x01"):
            sha = row[1:]
        elif row.startswith("+++ "):
            rel = row[6:] if row.startswith("+++ b/") else rel
        elif row.startswith("+") and MARK.search(row):
            found.append((sha, rel, row[1:].strip()))
    return found


def reply(ev: dict) -> dict | None:
    found = added(kit.root(ev), "-10")
    if not found:
        return None
    lines = [f"[watch.todos] {len(found)} marker line(s) added in the last 10 commits:"]
    lines += [f"  {rel} ({sha}): {text[:100]}" for sha, rel, text in found[:SHOWN]]
    lines += [f"  ... and {len(found) - SHOWN} more"] * (len(found) > SHOWN)
    return kit.context("SessionStart", "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad = ["spoke with no markers"] * (reply(ev) is not None)
    (top / "a.py").write_text("x = 1  # TODO fix this\ny = 2\n", encoding="utf-8")
    kit.git(top, "add", "a.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add a")
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["did not name the TODO"] * ("a.py" not in text or "TODO fix this" not in text)
    (top / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    kit.git(top, "commit", "-aq", "--no-verify", "-m", "fix a")
    bad += ["counted a removed TODO"] * ("1 marker" not in (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", ""))
    (top / "b.py").write_text("\n".join(f"# FIXME {i}" for i in range(12)) + "\n", encoding="utf-8")
    kit.git(top, "add", "b.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add b")
    text = reply(ev)["hookSpecificOutput"]["additionalContext"]
    bad += ["commit not named"] * (kit.git(top, "rev-parse", "--short", "HEAD").strip() not in text)
    bad += ["more than 8 shown"] * (text.count("b.py") != SHOWN or "and 5 more" not in text)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_todos.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['SessionStart'] if "watch_todos.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['SessionStart'] and bool(wired))
    return kit.report("WATCH TODOS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
