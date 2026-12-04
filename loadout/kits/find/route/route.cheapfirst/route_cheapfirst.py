"""route.cheapfirst: for a prompt, prints the cheapest model and effort the ladder's table gives its kind of work.

    UserPromptSubmit hook:  python -S -B .claude/hooks/route_cheapfirst.py --hook
    python route_cheapfirst.py --selftest

Card 169, bred from route.ladder x openrouter-model-routing (far crossover): the ladder is a fixed table; the routing
skill sorts work by kind; this child sorts a prompt by its words and names the setting the ladder gives that kind.
Kinds: debug (debug, fix, traceback, error), design (design, architect, plan, compare, trade-off), find (find, list,
rename, grep, where); debug is tried first. The table is route/ladder.json in the git folder: {kind: {"model": ...,
"effort": ...}}. One line, at most 120 bytes. Silent when no kind word is found, when there is no table, or when the
table has no row for the kind. Builds the core only: it keeps no record of which setting held an answer, so it cannot
yet show that a cheaper pick was as good. Standard library only; never calls a model or the network. Cost every
session: one hook run a prompt; at most 120 bytes when it speaks; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

KINDS = (("debug", re.compile(r"\b(debug|fix|traceback|error)\b", re.I)),
         ("design", re.compile(r"\b(design|architect|plan|compare|trade-?off)\b", re.I)),
         ("find", re.compile(r"\b(find|list|rename|grep|where)\b", re.I)))


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    text = kit.prompt(ev)
    kind = next((name for name, word in KINDS if word.search(text)), "")
    if not kind:
        return None
    table = kit.load(kit.root(ev), "route/ladder.json", {})
    row = table.get(kind) if isinstance(table, dict) else None
    if not isinstance(row, dict):
        return None
    line = f"[cheapfirst] {kind}: model {row.get('model', '?')}, effort {row.get('effort', '?')} (ladder)"
    return kit.context("UserPromptSubmit", line[:120])


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text: {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": text}
    kit.save(top, "route/ladder.json", {"find": {"model": "haiku", "effort": "low"},
                                        "design": {"model": "opus", "effort": "high"}})
    bad = []
    said = reply(ev("list every comment in src"))
    bad += ["a find prompt got no line"] * (said is None or "find: model haiku" not in said["hookSpecificOutput"]["additionalContext"])
    said = reply(ev("design a cache for the index"))
    bad += ["a design prompt got no opus line"] * (said is None or "model opus" not in said["hookSpecificOutput"]["additionalContext"])
    bad += ["a plain prompt spoke"] * (reply(ev("hello there")) is not None)
    bad += ["a debug prompt with no debug row spoke"] * (reply(ev("debug this crash")) is not None)
    bare = kit.sandbox()
    bad += ["spoke with no table"] * (reply({"hook_event_name": "UserPromptSubmit", "cwd": str(bare),
                                             "prompt": "find the bug"}) is not None)
    return kit.report("route.cheapfirst", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
