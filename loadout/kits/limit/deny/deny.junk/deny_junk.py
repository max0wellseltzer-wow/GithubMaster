"""deny.junk: refuse Grep and Glob into generated folders, and Read of minified files and git objects.

    PreToolUse (Read|Grep|Glob) hook:  python -S -B .claude/hooks/deny_junk.py --hook
    python deny_junk.py --selftest

One Grep or Glob aimed into node_modules, .venv, venv, site-packages, dist, build, __pycache__, .tox or .mypy_cache
pours tens of KB of generated text into the context, and every byte is paid again on every later turn. Refused when the
tool's `path` (or a Glob's `pattern`) has one of those names as a whole path part (`rebuild/` is not `build/`). A Read of
`*.min.js`, `*.min.css` or anything under `.git/objects` is refused: machine-made, read the source it came from. A Read of
one named file inside node_modules is allowed. GHM_JUNK_FOLDERS (comma list) in the environment replaces the folder names.
Cost every session: one hook run per Read, Grep and Glob; no tokens unless it refuses.
Measured: not measured.
Origin: Forge (max0wellseltzer-wow/forge), forge/pieces/junk.py; Forge sources S553 S101 S123 S298 S100 S059 S052 S042
(docs/06-sources.md: the price of junk reads). Sits beside deny.base and deny.tools, which deny by tool and by path.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

# the second line: what gitingest also leaves out of a repo it reads (its DEFAULT_IGNORE_PATTERNS, MIT); a folder people keep source in is not taken
FOLDERS = ("node_modules,.venv,venv,site-packages,dist,build,__pycache__,.tox,.mypy_cache,"
           ".nox,.pytest_cache,.ruff_cache,.gradle,.next,.nuxt,.svelte-kit,.parcel-cache,.turbo,bower_components,.eggs,.terraform")
NEVER = re.compile(r"\.min\.(js|css)$|(^|[/\\])\.git[/\\]objects([/\\]|$)")


def reply(ev: dict, folders: str | None = None) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse":
        return None
    names = [f.strip() for f in (folders or os.environ.get("GHM_JUNK_FOLDERS") or FOLDERS).split(",") if f.strip()]
    tool, ask = ev.get("tool_name"), ev.get("tool_input") or {}
    if tool == "Read":
        path = str(ask.get("file_path") or "")
        if NEVER.search(path):
            return kit.deny(f"REFUSED by deny.junk: {path} is machine-made (minified or a git object). Read the source file it came from.")
        return None
    if tool not in ("Grep", "Glob"):
        return None
    for target in (str(ask.get("path") or ""), str(ask.get("pattern") or "") if tool == "Glob" else ""):
        hit = next((p for p in re.split(r"[/\\]", target) if p in names), None)
        if hit:
            return kit.deny(f"REFUSED by deny.junk: {tool} into '{hit}/' sweeps generated files into the context. "
                            "Search the project's own source instead, or Read one named file there.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    def say(tool, folders=None, **ask):
        got = reply({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(top), "tool_input": ask}, folders)
        return got and got["hookSpecificOutput"]["permissionDecisionReason"]
    refused = [("Grep", dict(pattern="def x", path="/r/node_modules"), "node_modules"), ("Glob", dict(pattern=".venv/**/*.py"), ".venv"),
               ("Grep", dict(pattern="x", path="/r/web/.next"), ".next"),
               ("Read", dict(file_path="/r/static/app.min.js"), "machine-made"), ("Read", dict(file_path="/r/a.min.css"), "machine-made"),
               ("Read", dict(file_path="/r/.git/objects/ab/cdef"), "machine-made")]
    for tool, ask, word in refused:
        bad += [f"{tool} {ask} not refused"] * (word not in str(say(tool, **ask)))
    allowed = [("Read", dict(file_path="/r/node_modules/pkg/README.md")), ("Grep", dict(pattern="build", path="/r/src")),
               ("Glob", dict(pattern="src/**/*.py")), ("Grep", dict(pattern="x", path="/r/rebuild")),
               ("Read", dict(file_path="/r/min.js")), ("Bash", dict(command="ls node_modules"))]
    for tool, ask in allowed:
        bad += [f"{tool} {ask} refused"] * bool(say(tool, **ask))
    bad += ["own folder list ignored"] * bool(say("Grep", folders="vendor", pattern="x", path="/r/dist"))
    bad += ["own folder not refused"] * (not say("Grep", folders="vendor", pattern="x", path="/r/vendor"))
    bad += ["spoke on another event"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Grep", "tool_input": {"path": "/r/dist"}}) is not None)
    return kit.report("deny.junk", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
