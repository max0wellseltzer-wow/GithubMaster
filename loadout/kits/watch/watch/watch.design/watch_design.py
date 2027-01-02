"""watch.design: an edit that brings a colour, radius or font size past the design system is told the nearest token.

    PostToolUse hook:  python -S -B .claude/hooks/watch_design.py --hook     Edit, Write, MultiEdit
    python watch_design.py --selftest

The system is the colours named by CSS custom properties in the workspace, and by a DESIGN.md at its root
(index.design reads both; every theme's value of a name counts). An edit to a
style-bearing file that writes a raw colour (as a value: after a style property, a colour attribute or name, or in a
bracketed class; never a link's #target, an issue number, an #id or a comment) is answered: the
token that holds that exact value (use var(--name)), or, when none does, the nearest token and how far it is (use
it, or add the new colour to the system on purpose). Radii and font sizes are judged the same way against the custom
properties that hold one length (--radius-md: 8px, --text-sm: 14px); within 0.5 px of a token is not drift.
Each value is said once per session and file (kept in watch-design.json in the git folder).
Silent when the workspace has no tokens of that kind, for files that carry no style, and for values
written as var(--...). It refuses nothing: the edit is already made; the next one can use the token.
"""

from __future__ import annotations

import itertools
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


STATE, SESSIONS, SAID = "watch-design.json", 20, 200
LENGTH = re.compile(r"(?<![\w.-])(\d*\.?\d+)(px|rem)?(?![\w.%-])")
TOLERANCE = 0.5          # px: a rem written as px lands this close
PILL = 999               # a radius this large means "round", not a step of the scale
KINDS = {"font size": (re.compile(r"font-?size|^--(text|fs)-", re.I), (design.SIZE, design.JS_SIZE)),
         "radius": (re.compile(r"radi|rounded", re.I), (design.RADIUS, design.JS_RADIUS))}


def pixels(number: str, unit: str) -> float:
    return float(number) * (16 if unit == "rem" else 1)


def sizes(text: str) -> set:
    """Each raw (kind, spelling, px) radius or font size the text sets."""
    text, out = NOISE.sub(" ", text), set()
    for kind, (_, patterns) in KINDS.items():
        for pattern in patterns:
            for found in pattern.findall(text):
                value = found if isinstance(found, str) else "".join(found)
                if "(" in value:                     # var(), calc(), clamp(): not a raw step
                    continue
                for number, unit in LENGTH.findall(value):
                    px = pixels(number, unit)
                    if 0 < px < PILL:
                        out.add((kind, number + (unit or "px"), px))
    return out


def scales(top: Path) -> dict:
    """{kind: {token name: px}} from the custom properties that hold exactly one length."""
    out = {kind: {} for kind in KINDS}
    for path in design.styled(top):
        for name, value in design.TOKEN.findall(path.read_text(encoding="utf-8", errors="replace")):
            one = LENGTH.fullmatch(value.strip())
            if one and one[2]:
                for kind, (named, _) in KINDS.items():
                    if named.search(name):
                        out[kind][name] = pixels(one[1], one[2])
    return out


def colour_lines(raw: set, system: dict, text: str) -> list:
    """(what, line) for each written colour worth saying."""
    lines = []
    pairs = [(name, value) for name, values in system["shades"].items() for value in values]
    for colour in sorted(raw):
        same = [k for k, v in pairs if v == colour]
        if same:
            if not any(k in text for k in same):
                use = (f"DESIGN.md names it: define {same[0]} in the style sheet and write var({same[0]})" if same[0] in system["doc"]
                       else f"write var({same[0]}) so a change to it reaches here")
                lines.append((colour, f"  {colour} is the token {same[0]}: {use}"))
            continue
        near, value = min(pairs, key=lambda kv: design.gap(colour, kv[1]))
        lines.append((colour, f"  {colour} is in no token; nearest {near} ({value}, distance {design.gap(colour, value):.0f}): use it, "
                              "or add the new colour to the system on purpose"))
    return lines


def size_lines(raw: set, scale: dict, text: str) -> list:
    lines = []
    for kind, said, px in sorted(raw):
        tokens = scale[kind]
        if not tokens:
            continue
        near = min(tokens, key=lambda k: abs(tokens[k] - px))
        what = f"{kind} {said}"
        if tokens[near] == px:
            if near not in text:
                lines.append((what, f"  {what} is the token {near}: write var({near})"))
        elif abs(tokens[near] - px) > TOLERANCE:
            lines.append((what, f"  {what} is in no token; nearest {near} ({tokens[near]:g}px): use it, "
                                "or add the new step to the system on purpose"))
    return lines


def unsaid(top: Path, sid: str, name: str, lines: list) -> list:
    """The lines this session has not been told about this file, remembered as told."""
    state = kit.load(top, STATE)
    mine = state.pop(sid, [])
    fresh = [(f"{name}\0{what}", line) for what, line in lines]
    fresh = [(key, line) for key, line in fresh if key not in mine]
    if fresh:
        state[sid] = (mine + [key for key, _ in fresh])[-SAID:]      # popped and put back: the newest session is last
        try:
            kit.save(top, STATE, dict(list(state.items())[-SESSIONS:]))
        except OSError:
            pass                                                     # no place to remember: say it anyway
    return [line for _, line in fresh]


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    name = str(ask.get("file_path") or "")
    if Path(name).suffix.lower() not in design.STYLED:
        return None
    text = written(ask)
    raw, steps = colours(text, Path(name).suffix.lower()), sizes(text)
    if not raw and not steps:
        return None
    top, lines = kit.root(ev), []
    system = design.scan(top) if raw else {}
    if system.get("shades"):
        lines = colour_lines(raw, system, text)
    if steps:
        lines += size_lines(steps, scales(top), text)
    lines = unsaid(top, str(ev.get("session_id") or ""), name, lines) if lines else []
    if not lines:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
                                   f"[watch.design] {Path(name).name}:\n" + "\n".join(lines)}}


def selftest() -> int:
    top = kit.sandbox()
    (top / "tokens.css").write_text(":root{--brand:#e0442c;--ink:#111111}", encoding="utf-8")
    turn = itertools.count()                          # a session of its own per case: nothing is "already said"
    ev = lambda path, **ask: {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": "Edit",
                              "session_id": str(next(turn)), "tool_input": {"file_path": str(top / path), **ask}}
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
    once = {**ev("r.css", new_string="p{color:#e2462e}"), "session_id": "one"}
    bad += ["silent the first time"] * (reply(once) is None)
    bad += ["said the same colour twice to one session"] * (reply(once) is not None)
    bad += ["another file was silenced"] * (reply({**once, "tool_input": {**once["tool_input"], "file_path": str(top / "s.css")}}) is None)
    bad += ["another session was silenced"] * (reply({**once, "session_id": "two"}) is None)
    bad += ["spoke of sizes with no size token"] * (reply(ev("a.css", new_string="p{border-radius:13px;font-size:13.5px}")) is not None)
    (top / "scale.css").write_text(":root{--radius-md:8px;--text-sm:.875rem;--text-lg:18px;--text-ink:#111111}", encoding="utf-8")
    said = say(reply(ev("a.css", new_string="p{border-radius:13px 13px 0 0;font-size:15px}")))
    bad += [f"missed the radius: {said}"] * ("radius 13px is in no token; nearest --radius-md (8px)" not in said)
    bad += [f"missed the font size: {said}"] * ("font size 15px is in no token; nearest --text-sm (14px)" not in said)
    said = say(reply(ev("c.jsx", new_string="<p style={{fontSize: 18, borderRadius: '0.5rem'}}/>")))
    bad += [f"missed a React step: {said}"] * ("18px is the token --text-lg" not in said or "0.5rem is the token --radius-md" not in said)
    for text in ("p{font-size:14.4px}", "p{border-radius:9999px}", "p{border-radius:50%;font-size:1.2em}",
                 "p{border-radius:var(--radius-md, 13px);font-size:calc(13px + 1vw)}", "p{margin:13px} /* font-size:40px */"):
        bad += [f"spoke on {text}: {say(reply(ev('a.css', new_string=text)))}"] * (reply(ev("a.css", new_string=text)) is not None)
    (top / "scale.css").unlink()
    (top / "tokens.css").write_text(":root{--bg:#fbfaf7}\n.dark{--bg:#171614}", encoding="utf-8")
    bad += ["a light value is called off-palette once a dark one exists"] * ("is the token --bg" not in say(reply(ev("a.css", new_string="h1{color:#fbfaf7}"))))
    bad += ["the dark value is not a token"] * ("is the token --bg" not in say(reply(ev("a.css", new_string="h1{color:#171614}"))))
    (top / "DESIGN.md").write_text('---\ncolors:\n  ruby: "#ea2261"\n---\n', encoding="utf-8")
    said = say(reply(ev("a.css", new_string="h1{color:#ea2261}")))
    bad += [f"DESIGN.md's colour has no name, or var() is offered undefined: {said}"] * ("DESIGN.md names it" not in said)
    (top / "DESIGN.md").unlink()
    (top / "tokens.css").unlink()
    bad += ["spoke with no system"] * (reply(ev("a.css", new_string="h1{color:#123456}")) is not None)
    return kit.report("watch.design", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
