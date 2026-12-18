"""route.cwdpin: rewrites the relative paths in a Task brief to absolute ones under the session's folder, when they exist.

Card 179, bred from subagent-preamble x route.pool (pollination): the preamble hands the rules, the pool hands the
helpers; this child hands each helper the exact working folder, so a worker never works in the wrong place.

Hook: PreToolUse, matcher Task (wired by install.py). A path is a token with a slash in it that is not a URL or
already absolute. If it exists under the event's cwd, the brief is answered with updatedInput holding the absolute
path; each rewrite is appended to cwdpin.log in the git folder. Silent when nothing changes. No permission decision is
set: the hook only changes the brief. Cost every session: one hook run per spawn; 0 at start. Measured: not measured.
"""

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

LOG = "cwdpin.log"
REL = re.compile(r"(?<![\w./-])((?:\.{1,2}/)?[\w.-]+(?:/[\w.-]+)+)")


def rewrite(text: str, cwd: Path) -> tuple:
    done = []

    def fix(match: re.Match) -> str:
        found = cwd / match.group(1)
        if not found.exists():
            return match.group(1)
        done.append((match.group(1), str(found.resolve())))
        return str(found.resolve())

    return REL.sub(fix, text), done


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    if ev.get("hook_event_name") != "PreToolUse" or not isinstance(ask, dict) or not isinstance(ask.get("prompt"), str):
        return None
    cwd = Path(ev.get("cwd") or os.getcwd()).resolve()
    text, done = rewrite(ask["prompt"], cwd)
    if not done:
        return None
    top = kit.root(ev)
    with (kit.home(top) / LOG).open("a", encoding="utf-8") as log:
        log.writelines(f"{old} -> {new}\n" for old, new in done)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {**ask, "prompt": text}}}


def selftest() -> int:
    top = kit.sandbox()
    (top / "src").mkdir()
    (top / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    ev = lambda prompt: {"hook_event_name": "PreToolUse", "tool_name": "Task", "cwd": str(top),
                         "tool_input": {"prompt": prompt, "description": "d"}}
    bad = []
    said = reply(ev("Fix src/a.py and read docs/none.md, see https://x.io/y"))
    got = said["hookSpecificOutput"]["updatedInput"]["prompt"] if said else ""
    bad += ["an existing path was not made absolute"] * (str((top / "src" / "a.py").resolve()) not in got)
    bad += ["a missing path was rewritten"] * ("docs/none.md" not in got or "absolute" in got)
    bad += ["a URL was rewritten"] * ("https://x.io/y" not in got)
    bad += ["no rewrite was logged"] * (not (kit.home(top) / LOG).is_file())
    bad += ["spoke with nothing to rewrite"] * (reply(ev("Read docs/none.md only")) is not None)
    bad += ["spoke on a non-Task event"] * (reply({"hook_event_name": "PostToolUse", "tool_input": {"prompt": "src/a.py"}}) is not None)
    return kit.report("ROUTE CWDPIN", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
