"""watch.dress: text that cannot be read on its background is named, with the token that can.

    PostToolUse hook:  python -S -B .claude/hooks/watch_dress.py --hook          Edit, Write, MultiEdit
    python watch_dress.py --check PATH [PATH ...]   a DESIGN.md, a style file or a folder; exit 1 when it finds any
    python watch_dress.py --selftest

A pair is a `color` and a `background` set in one style rule or one inline style. Under WCAG's 4.5:1 (3:1 for
text of 24px, or 18.66px bold) it is named, with the ratio and the nearest design token that passes on that
background. Tokens are the CSS custom properties and the DESIGN.md colours index.design reads. After an edit the
whole file is read, so a rule whose other half was already there is judged too, and only rules the edit touched.
On a DESIGN.md it also names component references that point at nothing.

Quiet when unsure: gradients, images, see-through colours, a var() it does not know, disabled and placeholder
rules, utility classes, text and background set in different rules. A name with several values (light and dark)
is reported only when every combination fails. It refuses nothing.

The DESIGN.md form is VoltAgent/awesome-design-md's (MIT).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = [p for p in HERE.parents if p.name == "kits"][:1]
sys.path[:0] = [str(HERE)] + [str(p) for p in KITS] + [str(p / "find" / "index" / "index.design") for p in KITS]
import hookkit as kit  # noqa: E402
import index_design as design  # noqa: E402

NEED, NEED_LARGE, LONGEST, SHOWN = 4.5, 3.0, 300_000, 5
MOST_FILES = 800     # design.styled's cap: a scan that reached it did not see every definition
EXEMPT = re.compile(r"disabled|placeholder|divider", re.I)
GROUNDS = re.compile(r"bg|background|surface|border|shadow|overlay", re.I)      # names never offered as text
NAMED = {"white": "#ffffff", "black": "#000000"}
BLOCK = re.compile(r"\{([^{}]*)\}")
SHEET_IN_PAGE = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
INLINE = re.compile(r"""\bstyle\s*=\s*(?:"([^"]*)"|'([^']*)'|\{\{([^{}]*)\}\})""")


def solid(value: str) -> str | None:
    """The one opaque colour a value names, or None (a gradient, an image, see-through, two things)."""
    value = NAMED.get(value.lower(), value)
    if not design.COLOUR.fullmatch(value):
        return None
    one = design.canon(value)
    return one if len(one) == 7 else None


def ratio(one: str, two: str) -> float:
    """WCAG 2.x contrast of two #rrggbb colours, 1 to 21."""
    def light(colour: str) -> float:
        parts = [c / 255 for c in design.rgb(colour)]
        r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    low, high = sorted((light(one), light(two)))
    return (high + 0.05) / (low + 0.05)


def needed(size: str, weight: str) -> float:
    got = re.fullmatch(r"([\d.]+)(px|pt|rem)?", size)
    if not got:
        return NEED
    pixels = float(got[1]) * {"pt": 4 / 3, "rem": 16}.get(got[2], 1)
    bold = weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 700)
    return NEED_LARGE if pixels >= 24 or (bold and pixels >= 18.66) else NEED


def blocks(text: str, suffix: str):
    """Each (start, end, selector, declarations, separator) that holds one element's styles."""
    text = re.sub(r"/\*.*?\*/|<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    sheets = [(0, text)] if suffix in design.SHEETS else [(m.start(1), m[1]) for m in SHEET_IN_PAGE.finditer(text)]
    for at, sheet in sheets:
        for m in BLOCK.finditer(sheet):
            head = max(sheet.rfind(mark, 0, m.start()) for mark in "{};") + 1
            yield at + head, at + m.end(), sheet[head:m.start()].strip(), m[1], ";"
    if suffix in design.SHEETS:
        return
    for m in INLINE.finditer(text):
        body = next(g for g in m.groups() if g is not None)
        yield m.start(), m.end(), "", body, r",(?![^()]*\))" if m[3] is not None else ";"


def declared(body: str, separator: str) -> dict:
    """property -> value, the later one winning, camelCase read as its CSS name."""
    out = {}
    for part in re.split(separator, body):
        name, colon, value = part.partition(":")
        if colon:
            name = re.sub(r"(?<=[a-z])([A-Z])", r"-\1", name.strip().strip("\"'")).lower()
            out[name] = re.sub(r"\s*!\s*important", "", value).strip().strip("\"'").strip()
    return out


class Tokens:
    """The workspace's colour tokens, scanned only when a rule needs them."""

    def __init__(self, root: Path):
        self.root, self.found = root, None

    def scan(self) -> dict:
        if self.found is None:
            self.found = design.scan(self.root)
        return self.found

    def shades(self) -> dict:
        return self.scan()["shades"]

    def values(self, value: str, page: str) -> list:
        """Every opaque colour a declared value can be; [] when unsure. The page's own definitions of a var()
        win; the workspace's count only when every file was read and every definition is a plain colour."""
        used = re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", value)
        if not used:
            found = [value]
        else:
            found = [v.strip() for name, v in design.TOKEN.findall(page) if name == used[1]]
            if not found:
                found = self.shades().get(used[1], [])
                if used[1] in self.scan()["unsure"] or self.scan()["files"] >= MOST_FILES:
                    return []
        got = [solid(re.sub(r"\s*!\s*important", "", v)) for v in found]
        return got if all(got) else []

    def passing(self, text: str, grounds: list, need: float, page: str) -> str:
        """The token nearest the wanted text colour that reads on every ground (the page's own tokens when it
        has any, else the workspace's), else black or white."""
        own = [(name, solid(value.strip())) for name, value in design.TOKEN.findall(page)]
        pool = [kv for kv in own if kv[1]] or [(name, colour) for name, values in self.shades().items() for colour in values]
        good = [(name, colour) for name, colour in pool if not GROUNDS.search(name) and len(colour) == 7 and all(ratio(colour, g) >= need for g in grounds)]
        if good:
            name, colour = min(good, key=lambda kv: design.gap(text, kv[1]))
            return f"{name} ({colour})"
        return max(("#000000", "#ffffff"), key=lambda c: min(ratio(c, g) for g in grounds))


def unreadable(text: str, suffix: str, tokens: Tokens) -> list:
    """(start, end, line) for each rule whose text cannot be read on its own background."""
    out = []
    for start, end, selector, body, separator in blocks(text, suffix):
        said = declared(body, separator)
        ink, ground = said.get("color"), said.get("background-color") or said.get("background")
        if not ink or not ground or "background-image" in said or EXEMPT.search(selector) \
                or re.fullmatch(r"[0-8](px)?", said.get("height", "")):
            continue
        inks, grounds = tokens.values(ink, text), tokens.values(ground, text)
        if not inks or not grounds:
            continue
        need = needed(said.get("font-size", ""), said.get("font-weight", ""))
        best, front, back = max(((ratio(i, g), i, g) for i in inks for g in grounds))
        if best >= need:
            continue
        name = " ".join(selector.split())[:40] or "inline style"
        out.append((start, end, f"  {name}: text {ink} on {ground} is {best:.2f}:1, needs {need}:1"
                                f"{' (invisible)' if front == back else ''}; {tokens.passing(front, grounds, need, text)} passes"))
    return out


def lint(path: Path) -> list:
    """A DESIGN.md's broken references and unreadable component pairs, one line each."""
    top = design.front(path)
    colours = top.get("colors") if isinstance(top.get("colors"), dict) else {}
    parts = top.get("components") if isinstance(top.get("components"), dict) else {}
    if not colours:
        return ["  no `colors:` in front matter: nothing to hold a page to"]

    def follow(value: str):
        """What a literal or a {group.name} stands for; None when it points at nothing."""
        ref = re.fullmatch(r"\{([\w.-]+)\}", value)
        here = top if ref else value
        for key in ref[1].split(".") if ref else []:
            here = here.get(key) if isinstance(here, dict) else None
        return here

    out = []
    for part, fields in parts.items():
        if not isinstance(fields, dict):
            continue
        for field, value in fields.items():
            if isinstance(value, str):
                out += [f"  {part}.{field}: {{{ref}}} is defined nowhere"
                        for ref in re.findall(r"\{([\w.-]+)\}", value) if follow("{%s}" % ref) is None]
        ink, ground = [solid(v) if isinstance(v, str) else None for v in
                       (follow(str(fields.get(k, ""))) for k in ("textColor", "backgroundColor"))]
        if not ink or not ground or EXEMPT.search(part):
            continue
        font = follow(str(fields.get("typography", "")))
        font = font if isinstance(font, dict) else {}
        need = needed(str(font.get("fontSize", "")), str(font.get("fontWeight", "")))
        if ratio(ink, ground) < need:
            out.append(f"  {part}: text {ink} on {ground} is {ratio(ink, ground):.2f}:1, needs {need}:1"
                       f"{' (invisible)' if ink == ground else ''}")
    return out


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    path = Path(str(ask.get("file_path") or ""))
    suffix = path.suffix.lower()
    if path.name != "DESIGN.md" and suffix not in design.STYLED:
        return None
    if not path.is_absolute():
        path = kit.root(ev) / path
    try:
        if path.stat().st_size > LONGEST:
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if path.name == "DESIGN.md":
        lines = lint(path)
    else:
        edits = [ask, *(e for e in ask.get("edits") or [] if isinstance(e, dict))]
        new = [s for e in edits for s in (e.get("content"), e.get("new_string")) if isinstance(s, str) and s.strip()]
        spans = [(m.start(), m.end()) for s in new for m in re.finditer(re.escape(s), text)]
        lines = [line for start, end, line in unreadable(text, suffix, Tokens(kit.root(ev)))
                 if any(start < b and a < end for a, b in spans)]
    if not lines:
        return None
    more = [f"  and {len(lines) - SHOWN} more (watch_dress.py --check)"] if len(lines) > SHOWN else []
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "additionalContext": "\n".join([f"[watch.dress] {path.name}:", *lines[:SHOWN], *more])}}


def check(paths: list) -> int:
    count = 0
    for given in paths:
        path = Path(given).resolve()
        if path.is_dir():
            root, files = path, [*design.styled(path), *[p for p in [path / "DESIGN.md"] if p.is_file()]]
        elif path.is_file():
            root, files = path.parent, [path]
        else:
            print(f"{given}: no such file")
            return 2
        tokens = Tokens(root)
        for file in files:
            lines = (lint(file) if file.suffix.lower() == ".md" else
                     [line for _, _, line in unreadable(file.read_text(encoding="utf-8", errors="replace")[:LONGEST],
                                                        file.suffix.lower(), tokens)])
            if lines:
                count += len(lines)
                print("\n".join([str(file), *lines]))
    print(f"watch.dress: {count} finding(s)")
    return 1 if count else 0


def selftest() -> int:
    top = kit.sandbox()
    (top / "DESIGN.md").write_text('---\ncolors:\n  ink: "#0d253d"\n  canvas: "#ffffff"\n  pale: "#dddddd"\ncomponents:\n'
                                   '  hero:\n    backgroundColor: "{colors.canvas}"\n    textColor: "{colors.canvas}"\n'
                                   '  card:\n    backgroundColor: "{colors.canvas}"\n    textColor: "{colors.ink}"\n'
                                   '    rounded: "{rounded.lg}"\n  button-disabled:\n    backgroundColor: "{colors.canvas}"\n'
                                   '    textColor: "{colors.pale}"\n---\n', encoding="utf-8")

    def said(name: str, body: str, new: str | None = None) -> str:
        (top / name).write_text(body, encoding="utf-8")
        ev = {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": "Edit",
              "tool_input": {"file_path": str(top / name), "new_string": body if new is None else new}}
        return (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")

    bad = []
    loud = {"a.css": "h1 { color: #fff; background: white }", "b.css": ".x{background-color:var(--pale);color:var(--canvas)}",
            "c.html": '<p style="color:#aaaaaa;background:#ffffff">x</p>', "d.jsx": "<p style={{color: '#fff', backgroundColor: 'rgb(250, 250, 250)'}}/>",
            "e.html": "<style>\n/* a } */\n.k{color:#777;background:#888}\n</style>", "f.scss": "nav { a { color:#eee; background:#fff } }"}
    for name, body in loud.items():
        bad += [f"missed an unreadable pair in {name}"] * (":1, needs" not in said(name, body))
    bad += ["an invisible pair is not called so, or no token is offered"] * (
        "(invisible); --ink (#0d253d) passes" not in said("a.css", loud["a.css"]))
    quiet = {"readable": "h1{color:#000;background:#fff}", "large": "h1{color:#888;background:#fff;font-size:32px}",
             "gradient": "h1{color:#fff;background:linear-gradient(#fff,#000)}", "see-through": "h1{color:#fff;background:rgba(0,0,0,.5)}",
             "a divider": ".divider{color:#6061aa;background:#6061aa}", "unknown var": "h1{color:var(--no);background:#fff}", "disabled": "b:disabled{color:#ddd;background:#fff}",
             "two rules": "a{color:#fff} b{background:#fff}", "image": "h1{color:#fff;background:#fff;background-image:url(x.png)}",
             "a comment": "/* h1{color:#fff;background:#fff} */", "clear": "h1{color:transparent;background:#fff}"}
    for what, body in quiet.items():
        got = said("q.css", body)
        bad += [f"spoke about {what}: {got}"] * bool(got)
    bad += ["spoke about a theme object that styles nothing"] * bool(said("t.js", "const t={color:'#fff',background:'#fff'}"))
    half = "h1 {\n  background: #ffffff;\n  color: #fefefe;\n}\np{color:#fff;background:#fff}\n"
    got = said("h.css", half, "color: #fefefe;")
    bad += ["missed a pair whose background was already there"] * ("h1:" not in got)
    bad += ["spoke about a rule the edit did not touch"] * ("p:" in got)
    (top / "two.css").write_text(":root{--bg:#ffffff;--fg:#000000}\n.dark{--bg:#000000;--fg:#ffffff}", encoding="utf-8")
    bad += ["spoke though one theme reads"] * bool(said("v.css", "i{color:var(--fg);background:var(--bg)}"))
    mixed = ":root{--a:#1a74ff;--a-bg:color-mix(in srgb, #1a74ff 10%, #fafafa)}\nb{color:var(--a);background:var(--a-bg)}"
    bad += ["read a color-mix() as its first colour"] * bool(said("m.css", mixed))
    own = "<style>:root{--paper:#000000}\nb{color:#fff;background:var(--paper)}</style>"
    (top / "0.css").write_text(":root{--paper:#fefefe}", encoding="utf-8")
    bad += ["another file's value beat the page's own"] * bool(said("own.html", own))
    bad += ["spoke about a 1px rule that holds no text"] * bool(said("l.css", "b{color:#ed6f5c;width:36px;height:1px;background:#ed6f5c}"))
    got = said("own.html", "<style>:root{--paper:#ffffff;--night:#102030}\nb{color:#eee;background:var(--paper)}</style>")
    bad += [f"offered another file's token when the page has its own: {got}"] * ("--night (#102030) passes" not in got)
    got = said("DESIGN.md", (top / "DESIGN.md").read_text(encoding="utf-8"))
    bad += [f"DESIGN.md: missed the invisible hero or the dangling reference: {got}"] * ("hero: text" not in got or "{rounded.lg} is defined nowhere" not in got)
    bad += ["DESIGN.md: spoke about a good or a disabled component"] * ("card: text" in got or "button-disabled:" in got)
    bad += ["check exits 0 with findings"] * (check([str(top / "DESIGN.md")]) != 1)
    return kit.report("watch.dress", bad)


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--check"]:
        return check(argv[1:] or ["."])
    kit.run(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
