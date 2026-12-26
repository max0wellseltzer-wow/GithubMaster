"""watch.design: an edit that brings a colour the design system lacks is told the nearest token.

    PostToolUse hook:  python -S -B .claude/hooks/watch_design.py --hook     Edit, Write, MultiEdit
    python watch_design.py --selftest

The system is the colours named by CSS custom properties in the workspace (index.design reads them). An edit to a
style-bearing file that writes a raw colour (as a value: after a style property, a colour attribute or name, or in a
bracketed class; never a link's #target, an issue number, an #id or a comment) is answered once per colour: the
token that holds that exact value (use var(--name)), or, when none does, the nearest token and how far it is (use
it, or add the new colour to the system on purpose). Silent when the workspace has no colour tokens, for files that carry no style, and for colours
written as var(--...). It refuses nothing: the edit is already made; the next one can use the token.
"""

from __future__ import annotations

import re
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


SHEETS = {".css", ".scss", ".sass", ".less"}
NOISE = re.compile(r"/\*.*?\*/|<!--.*?-->|\burl\([^)]*\)", re.S)
VALUE = re.compile(r":([^;{}]*)(?=[;}]|$)")                                   # in a style sheet: what a property is set to
STYLE = re.compile(r"(?:[\w-]*(?:colou?r|background|border|shadow|fill|stroke|outline|accent|gradient|\bbg)[\w-]*|--[\w-]+)[\"']?"
                   r"\s*[:=]\s*\{?\s*[\"'`]?([^;{}<>\n\"'`]*)|\[(#[0-9a-fA-F]{3,8})\]", re.I)     # in a page or a component


def colours(text: str, suffix: str) -> set:
    """Each raw colour the text gives something, one spelling each."""
    text = NOISE.sub(" ", text)
    values = VALUE.findall(text) if suffix in SHEETS else [a or b for a, b in STYLE.findall(text)]
    return {design.canon(c) for value in values for c in design.COLOUR.findall(value)}


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    name = str(ask.get("file_path") or "")
    if Path(name).suffix.lower() not in design.STYLED:
        return None
    raw = colours(written(ask), Path(name).suffix.lower())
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
    # a # that is no colour: a link's target, an issue number, an id, a comment; honest pages are full of them
    quiet = {"p.html": "<a href=\"#abc\">x</a> <a href='#facade'>y</a> <p>Fixed: issue #123, see: #456</p><b id=\"#add\">",
             "a.css": "#facade { margin: 0 } a:hover #abc { top: 0 } /* color: #123 is gone */ i{ fill:url(#fade) }",
             "b.jsx": "const to = '#abc'; // color of #123\n<Link to=\"#dad\">", "c.vue": "<a href=\"#bed\">background</a>"}
    for path, text in quiet.items():
        bad += [f"called no colour a colour in {path}: {say(reply(ev(path, new_string=text)))}"] * (reply(ev(path, new_string=text)) is not None)
    for path, text in {"p.html": "<p style=\"border: 1px solid #e0442c\">", "q.html": "<style>h1{color:#e0442c}</style>", "s.html": "<svg fill='#e0442c'>",
                       "b.jsx": "<p style={{color: '#e0442c'}}>", "d.jsx": "const brandColor = \"#e0442c\"", "e.tsx": "<p className=\"bg-[#e0442c]\">",
                       "c.vue": "  background: linear-gradient(#e0442c, #fff);", "t.scss": "$accent: #e0442c;", "a.css": "h1 {\n  box-shadow:\n    0 0 1px #e0442c\n}"}.items():
        bad += [f"missed the token's colour in {path}"] * ("is the token --brand" not in say(reply(ev(path, new_string=text))))
    (top / "tokens.css").unlink()
    bad += ["spoke with no system"] * (reply(ev("a.css", new_string="h1{color:#123456}")) is not None)
    return kit.report("watch.design", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
