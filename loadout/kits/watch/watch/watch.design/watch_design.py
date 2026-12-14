"""watch.design: an edit that brings a colour the design system lacks is told the nearest token.

    PostToolUse hook:  python -S -B .claude/hooks/watch_design.py --hook     Edit, Write, MultiEdit
    python watch_design.py --selftest

The system is the colours named by CSS custom properties in the workspace (index.design reads them). An edit to a
style-bearing file that writes a raw colour is answered once per colour: the token that holds that exact value
(use var(--name)), or, when none does, the nearest token and how far it is (use it, or add the new colour to the
system on purpose). Silent when the workspace has no colour tokens, for files that carry no style, and for colours
written as var(--...). It refuses nothing: the edit is already made; the next one can use the token.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = [p for p in HERE.parents if p.name == "kits"][:1]
sys.path[:0] = [str(HERE)] + [str(p) for p in KITS] + [str(p / "find" / "index" / "index.design") for p in KITS]
import hookkit as kit  # noqa: E402
import index_design as design  # noqa: E402   rgb, canon, gap, scan: one reading of colours, shared with index.design


def written(ask: dict) -> str:
    """The text one Edit, Write or MultiEdit call puts in the file."""
    parts = [str(ask.get("content") or ""), str(ask.get("new_string") or "")]
    parts += [str(e.get("new_string") or "") for e in ask.get("edits") or [] if isinstance(e, dict)]
    return "\n".join(parts)


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    name = str(ask.get("file_path") or "")
    if Path(name).suffix.lower() not in design.STYLED:
        return None
    raw = {design.canon(c) for c in design.COLOUR.findall(written(ask))}
    tokens = design.scan(kit.root(ev))["tokens"] if raw else {}
    if not tokens or not raw:
        return None
    lines = []
    for colour in sorted(raw):
        same = [k for k, v in tokens.items() if v == colour]
        if same:
            if not any(k in written(ask) for k in same):
                lines.append(f"  {colour} is the token {same[0]}: write var({same[0]}) so a change to it reaches here")
            continue
        near, far = min(((k, design.gap(colour, v)) for k, v in tokens.items()), key=lambda kv: kv[1])
        lines.append(f"  {colour} is in no token; nearest {near} ({tokens[near]}, distance {far:.0f}): use it, "
                     "or add the new colour to the system on purpose")
    if not lines:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
                                   f"[watch.design] {Path(name).name}:\n" + "\n".join(lines)}}


def selftest() -> int:
    top = kit.sandbox()
    (top / "tokens.css").write_text(":root{--brand:#e0442c;--ink:#111111}", encoding="utf-8")
    ev = lambda path, **ask: {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": "Edit",
                              "tool_input": {"file_path": str(top / path), **ask}}
    say = lambda out: (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad = ["spoke on a python file"] * (reply(ev("a.py", new_string="x = '#ff0000'")) is not None)
    bad += ["spoke on var()"] * (reply(ev("a.css", new_string="h1{color:var(--brand)}")) is not None)
    said = say(reply(ev("a.css", new_string="h1{color:#E0442C} p{color:#e2462e}")))
    bad += ["missed the exact token"] * ("#e0442c is the token --brand" not in said)
    bad += ["missed the near one"] * ("#e2462e is in no token; nearest --brand" not in said)
    multi = say(reply(ev("b.html", edits=[{"new_string": "<p style='color:rgb(17,17,17)'>"}])))
    bad += ["missed a MultiEdit rgb"] * ("--ink" not in multi)
    (top / "tokens.css").unlink()
    bad += ["spoke with no system"] * (reply(ev("a.css", new_string="h1{color:#123456}")) is not None)
    return kit.report("watch.design", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
