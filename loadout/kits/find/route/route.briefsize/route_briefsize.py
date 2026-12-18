"""route.briefsize: Counts the bytes of each subagent brief and flags a brief over 4000 bytes or with no file path in it.

    PreToolUse (Task) hook:  python -S -B .claude/hooks/route_briefsize.py --hook     one line, only when flagged
    python -S -B .claude/hooks/route_briefsize.py --selftest

Card 161, bred from route.dispatch x subagent-brief-memory (heterosis: dispatch routes, brief-memory audits after the
fact; this checks size and named files in one gate, before the spawn). Each brief's size and whether it names a file are
kept in the git folder through hookkit's load/save, never in tracked files, the last 50 of them. A flagged brief is
not blocked: the one line is added as context and the spawn goes on. Silent for every other tool and for a brief that
passes. Floor: right answers on the wide task no worse; no brief is changed.
Builds the core only: "names a file" is a regex over file-like words (a slash or a known extension); it does not check
that the file exists. Cost every session: 0 at start; one hook run per spawn. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "route-briefsize.json"
LIMIT, KEEP = 4000, 50
FILE = re.compile(r"[\w.-]+/[\w./-]+|[\w-]+\.(?:py|md|txt|json|tsv|toml|yaml|yml|ts|js|go|rs|sh|sql|html|css)\b")


def judge(text: str) -> list:
    """The reasons a brief is flagged: [] when it passes."""
    size = len(text.encode("utf-8"))
    reasons = []
    if size > LIMIT:
        reasons.append(f"{size} bytes, over {LIMIT}")
    if not FILE.search(text):
        reasons.append("names no file path")
    return reasons


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Task":
        return None
    ask = ev.get("tool_input")
    text = str(ask.get("prompt") or "") if isinstance(ask, dict) else ""
    top = kit.root(ev)
    size = len(text.encode("utf-8"))
    rows = kit.load(top, NAME, [])
    rows = (rows if isinstance(rows, list) else []) + [{"bytes": size, "flags": judge(text)}]
    kit.save(top, NAME, rows[-KEEP:])
    if not text or not judge(text):
        return None
    return kit.context("PreToolUse", f"route.briefsize: this brief is {'; '.join(judge(text))}. Spawn not blocked.")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, tool="Task": {"hook_event_name": "PreToolUse", "tool_name": tool,
                                    "tool_input": {"prompt": text}, "cwd": str(top)}
    bad = []
    flagged = reply(ev("x" * 5000 + " see src/app.py"))
    bad += ["a brief over 4000 bytes was not flagged"] * (flagged is None or "over 4000" not in str(flagged))
    bad += ["a brief with no file was not flagged"] * (reply(ev("please tidy things up")) is None)
    bad += ["a passing brief was flagged"] * (reply(ev("Fix the bug in loadout/kits/hookkit.py, line 40.")) is not None)
    bad += ["a Bash call was flagged"] * (reply(ev("ls", "Bash")) is not None)
    rows = kit.load(top, NAME, [])
    bad += [f"{len(rows)} Task briefs recorded, not 3"] * (len(rows) != 3)
    bad += ["a record lost its flags"] * (rows[0]["flags"] == [] or rows[2]["flags"] != [])
    return kit.report("route.briefsize", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
