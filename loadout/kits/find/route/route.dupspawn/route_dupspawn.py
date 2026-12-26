"""route.dupspawn: refuses a helper (Agent, once named Task) whose brief was already sent in this session.

    PreToolUse hook (matcher Agent|Task):  python -S -B .claude/hooks/route_dupspawn.py --hook
    python route_dupspawn.py --selftest

Card 172, bred from route.dispatch x route.cardpatch (mediant): dispatch sends, cardpatch rewrites; this child hashes each
brief and stops the same job going out twice. The key is the SHA-256 of the brief with any [d:<id>] tag, every space and
every newline removed, so a re-stamp or a reflow does not hide a repeat. Keys, with the id each first got (its [d:<id>]
tag, else the first 8 characters of the key), are kept in route/seen.json in the git folder. A repeat gets a PreToolUse
deny that names the earlier id. The card says exit 2; this build answers with hookkit's deny reply instead, which the
session reads the same way. Silent for any tool but Task and for a brief sent for the first time. Standard library only;
never calls a model or the network. Cost every session: one hook run per spawn; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TAG = re.compile(r"\[d:([0-9a-f]{8})\]")
BOOK = "route/seen.json"


def key(brief: str) -> str:
    bare = re.sub(r"\s+", "", TAG.sub("", brief))
    return hashlib.sha256(bare.encode("utf-8")).hexdigest()


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Agent", "Task"):
        return None
    top = kit.root(ev)
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    brief = str(ask.get("prompt") or "")
    seen = kit.load(top, BOOK, {})
    digest = key(brief)
    if digest in seen:
        return kit.deny(f"[dupspawn] this brief was already sent this session as {seen[digest]}. "
                        "Quote that id instead of sending it again.")
    tag = TAG.search(brief)
    seen[digest] = tag.group(1) if tag else digest[:8]
    kit.save(top, BOOK, seen)
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, **ask: {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": tool, "tool_input": ask}
    bad = []
    bad += ["a first-time brief was refused"] * (reply(ev("Task", prompt="Read src/a.py.")) is not None)
    again = reply(ev("Task", prompt="Read  src/a.py.\n"))
    bad += ["a repeat with new spacing was let through"] * (again is None)
    bad += ["the refusal does not deny"] * (again is not None and again["hookSpecificOutput"]["permissionDecision"] != "deny")
    tagged = reply(ev("Task", prompt="Read src/a.py. [d:0a1b2c3d]"))
    bad += ["a repeat with an id tag was let through"] * (tagged is None)
    bad += ["a different brief was refused"] * (reply(ev("Task", prompt="Read src/b.py.")) is not None)
    for name in ("Agent", "Task"):                     # the tool's name today, and before Claude Code 2.1.63
        reply(ev(name, prompt=f"Read {name}.py."))
        bad += [f"a repeat was let through under the name {name}"] * (reply(ev(name, prompt=f"Read {name}.py.")) is None)
    bad += ["a tool that starts no helper was judged"] * (reply(ev("Bash", command="ls")) is not None)
    return kit.report("route.dupspawn", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
