"""tools.codemode: after the same edit in N files, say once "do the rest with one command".

    PostToolUse hook (Edit):  python -S -B .claude/hooks/tools_codemode.py --hook
    python tools_codemode.py --selftest

"The same" is the same text taken out and the same text put in, line indents and outer blanks aside, in N different
files, whatever other calls stand between them (Claude Code wants a Read before each Edit). N is GHM_CODEMODE_N,
default 4. It speaks at most once a session (state in the git folder: codemode.json, never tracked) and is silent
otherwise. Until 2026-12-24 "like" was the tool's name alone, 8 in a row: it never saw this case, and spoke at the
eighth of any eight shell commands.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "codemode.json"


def limit() -> int:
    value = os.environ.get("GHM_CODEMODE_N", "")
    return int(value) if value.isascii() and value.isdigit() and int(value) > 1 else 4


def reply(ev: dict) -> dict | None:
    ask, sid = ev.get("tool_input"), str(ev.get("session_id") or "")
    if ev.get("hook_event_name") != "PostToolUse" or ev.get("tool_name") != "Edit" or not isinstance(ask, dict):
        return None
    old, new = ([line.strip() for line in str(ask.get(k) or "").strip().splitlines()] for k in ("old_string", "new_string"))
    if not old or not ask.get("file_path"):
        return None
    top = kit.root(ev)
    state = kit.load(top, NAME)
    if state.get("sid") != sid or not isinstance(state.get("files"), dict):
        state = {"sid": sid, "files": {}, "said": False}
    if state["said"]:
        return None
    key = hashlib.sha1(json.dumps([old, new]).encode("utf-8", "replace")).hexdigest()[:16]
    files = state["files"].setdefault(key, [])
    files += [str(ask["file_path"])] * (str(ask["file_path"]) not in files)
    state["said"] = len(files) >= limit()
    kit.save(top, NAME, state)
    if not state["said"]:
        return None
    return kit.context("PostToolUse", f"[codemode] the same edit in {len(files)} files: if more files need it, list them with one "
                                      "search and change the rest with one shell command (sed, or a short script), then look at the diff.")


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def edit(n: int, old: str = "import os", new: str = "import os  # x", sid: str = "s1", tool: str = "Edit") -> bool:
        return reply({"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": tool, "session_id": sid,
                      "tool_input": {"file_path": f"/r/f{n}.py", "old_string": old, "new_string": new, "command": f"ls {n}"}}) is not None

    spoke = []
    for n in range(12):                                   # read, edit, read, edit: the way Claude Code makes a session work
        spoke += [edit(n, tool="Read"), edit(n, "  import os\n" if n % 2 else "import os")]
    bad += [f"the same edit in 12 files: it spoke at calls {[i for i, s in enumerate(spoke) if s]}, not once at the 4th edit"] * (
        [i for i, s in enumerate(spoke) if s] != [7])
    for tool in ("Bash", "Read", "Grep", "Write"):
        bad += [f"it spoke in 12 unlike {tool} calls"] * any([edit(n, sid=tool, tool=tool) for n in range(12)])
    bad += ["it spoke at 12 different edits"] * any([edit(n, f"line {n}", "x", "s2") for n in range(12)])
    bad += ["it spoke at 12 edits of one file"] * any([edit(1, "a", "b", "s3") for _ in range(12)])
    bad += ["a new session did not speak at the 4th"] * ([edit(n, sid="s4") for n in range(5)] != [False, False, False, True, False])
    return kit.report("tools.codemode", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
