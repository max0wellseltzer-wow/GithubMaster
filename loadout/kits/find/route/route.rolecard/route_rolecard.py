"""route.rolecard: adds a short card for a role to a Task brief that names the role; prints a card on request.

    PreToolUse hook (matcher Task):  python -S -B .claude/hooks/route_rolecard.py --hook
    python route_rolecard.py <role>          prints the card for that role
    python route_rolecard.py --selftest

Card 171, bred from subagents.lean x subagent-brief-memory (grafting): lean trims a brief by hand; brief-memory names
the minimum files; this child keeps one card per role. The roles are in route/roles.toml in the git folder, one table
per role: files = [...] and rules = [...]. The card lists them, at most 500 bytes. A Task gets the card appended to its
brief (updatedInput) when its subagent_type is the role, or its brief has a line `role: <name>`. Silent when there is no
roles file, no role named, or the role has no table. Standard library only (tomllib); never calls a model or the
network. Cost every session: one hook run per spawn; card at most 500 bytes; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MAX = 500
ROLES = Path("route") / "roles.toml"


def roles(top: Path) -> dict:
    try:
        data = tomllib.loads((kit.home(top) / ROLES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {name: table for name, table in data.items() if isinstance(table, dict)}


def card(role: str, table: dict) -> str:
    files = ", ".join(str(x) for x in table.get("files", []))
    rules = "; ".join(str(x) for x in table.get("rules", []))
    text = f"[rolecard] {role}\nfiles: {files}\nrules: {rules}"
    return text.encode("utf-8")[:MAX].decode("utf-8", "ignore")


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Task":
        return None
    top = kit.root(ev)
    ask = dict(ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {})
    brief = str(ask.get("prompt") or "")
    named = str(ask.get("subagent_type") or "")
    table = roles(top)
    role = next((r for r in table if r == named or re.search(rf"^role:\s*{re.escape(r)}\s*$", brief, re.M)), None)
    if role is None:
        return None
    ask["prompt"] = brief + "\n\n" + card(role, table[role])
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": ask}}


def selftest() -> int:
    top = kit.sandbox()
    (kit.home(top) / "route").mkdir(parents=True, exist_ok=True)
    (kit.home(top) / ROLES).write_text('[reviewer]\nfiles = ["src/a.py"]\nrules = ["no edits"]\n'
                                       '[searcher]\nfiles = ["docs/"]\nrules = ["%s"]\n' % ("x" * 900), encoding="utf-8")
    ev = lambda tool, **ask: {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": tool, "tool_input": ask}
    bad = []
    by_type = reply(ev("Task", subagent_type="reviewer", prompt="Check the diff."))
    bad += ["a reviewer spawn got no card"] * (by_type is None or "[rolecard] reviewer" not in by_type["hookSpecificOutput"]["updatedInput"]["prompt"])
    by_line = reply(ev("Task", prompt="role: searcher\nfind the parser"))
    text = by_line["hookSpecificOutput"]["updatedInput"]["prompt"] if by_line else ""
    bad += ["a brief naming role searcher got no card"] * ("[rolecard] searcher" not in text)
    bad += ["a card was longer than 500 bytes"] * (len(card("searcher", roles(top)["searcher"]).encode("utf-8")) > 500)
    bad += ["a brief with no role was given a card"] * (reply(ev("Task", prompt="Just look around.")) is not None)
    bad += ["a non-Task tool was given a card"] * (reply(ev("Bash", command="ls", prompt="role: reviewer")) is not None)
    bare = kit.sandbox()
    bad += ["spoke with no roles file"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Task", "cwd": str(bare),
                                                  "tool_input": {"subagent_type": "reviewer"}}) is not None)
    return kit.report("route.rolecard", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] and not sys.argv[1].startswith("--"):
        table = roles(kit.root({})).get(sys.argv[1])
        if table is None:
            sys.exit(f"no role named {sys.argv[1]} in {ROLES.as_posix()}")
        print(card(sys.argv[1], table))
    else:
        kit.run(reply)
