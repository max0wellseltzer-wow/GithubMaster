"""junk.sweep: a Grep or Glob into a generated folder is refused, and so is a Read of a minified file or a git object.

    PreToolUse (Read|Grep|Glob) hook:  python -S -B .claude/hooks/junk_sweep.py
    python junk_sweep.py --selftest

One sweep of node_modules, .venv, site-packages, dist, build or __pycache__ can pour tens of KB into every later
request. A Grep whose path, or a Glob whose path or pattern, has one of those folders as a whole path part is denied,
with a pointer to the project's own source. Reading one named file in such a folder is allowed. A Read of *.min.js,
*.min.css or anything under .git/objects is always denied: machine-made, read the source it came from.
GHM_JUNK_FOLDERS in the environment (comma list) replaces the folder names.

Not seen: a shell find, grep -r or ls into those folders; a Grep with no path from a session folder that sits in
one. Names match whole parts only: "rebuild" is not "build". Cost: no model, no network, no state.
A malformed event leaves the guard silent, never the session stuck.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

FOLDERS = "node_modules,.venv,venv,site-packages,dist,build,__pycache__,.tox,.mypy_cache"
NEVER = re.compile(r"\.min\.(js|css)$|(^|[/\\])\.git[/\\]objects([/\\]|$)")


def reply(ev: dict) -> dict | None:
    ask, tool = ev.get("tool_input"), ev.get("tool_name")
    if not isinstance(ask, dict) or tool not in ("Read", "Grep", "Glob"):
        return None
    if tool == "Read":
        name = str(ask.get("file_path") or "")
        if NEVER.search(name):
            return kit.deny(f"{name} is machine-made (minified or a git object). Read the source file it came from.")
        return None
    names = {f.strip() for f in os.environ.get("GHM_JUNK_FOLDERS", FOLDERS).split(",") if f.strip()}
    for target in (str(ask.get("path") or ""), str(ask.get("pattern") or "") if tool == "Glob" else ""):
        hit = next((p for p in re.split(r"[/\\]", target) if p in names), None)
        if hit:
            return kit.deny(f"{tool} into '{hit}/' sweeps generated files into the context. "
                            "Search the project's own source instead, or Read one named file there.")
    return None


def selftest() -> int:
    bad = []

    def ask(tool, **inp):
        return reply({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp})

    stop = {"Grep node_modules": ask("Grep", pattern="def x", path="/r/node_modules"),
            "Glob .venv": ask("Glob", pattern=".venv/**/*.py"),
            "Read minified": ask("Read", file_path="/r/static/app.min.js"),
            "Read git object": ask("Read", file_path="/r/.git/objects/ab/cdef")}
    go = {"Read inside node_modules": ask("Read", file_path="/r/node_modules/pkg/README.md"),
          "Grep src": ask("Grep", pattern="build", path="/r/src"),
          "Glob src": ask("Glob", pattern="src/**/*.py"),
          "Grep rebuild": ask("Grep", pattern="x", path="/r/rebuild"),
          "Bash": ask("Bash", command="ls node_modules"),
          "a malformed input": reply({"tool_name": "Grep", "tool_input": "x"})}
    bad += [f"{k} let through" for k, v in stop.items() if v is None]
    bad += [f"{k} refused" for k, v in go.items() if v is not None]
    bad += ["the reason does not name the folder"] * ("node_modules" not in str(stop["Grep node_modules"]))
    os.environ["GHM_JUNK_FOLDERS"] = "vendor"
    bad += ["GHM_JUNK_FOLDERS not used (dist refused)"] * (ask("Grep", pattern="x", path="/r/dist") is not None)
    bad += ["GHM_JUNK_FOLDERS not used (vendor let through)"] * (ask("Grep", pattern="x", path="/r/vendor") is None)
    os.environ.pop("GHM_JUNK_FOLDERS")
    return kit.report("junk.sweep", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
