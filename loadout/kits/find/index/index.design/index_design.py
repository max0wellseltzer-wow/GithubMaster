"""index.design: reads a site's design tokens (colours, fonts, sizes, radii) and finds the near-twins that drift.

    python -S -B .claude/hooks/index_design.py [folder]              the inventory, with drift named
    python -S -B .claude/hooks/index_design.py [folder] --page <out.html>   also a one-page design system to open
    python -S -B .claude/hooks/index_design.py [folder] --json       the same, for a program
    python index_design.py --selftest

A brand looks the same everywhere when it uses few values, on purpose. Sites built by many prompts grow #1a1a1a
beside #1b1b1b and six font sizes where three were meant. This reads every style-bearing file (CSS, SCSS, HTML, JSX,
TSX, Vue, Svelte) under a folder, skipping dependencies and builds, and counts each colour (hex, rgb, hsl), font
family, font size, radius and shadow, in CSS (`font:` too) and in a React file's styles (fontSize, fontFamily,
borderRadius; a bare number is px). A # that is an anchor (href="#add") or an id (#add {}) is no colour. Tokens are the colours named by a CSS custom property (`--brand: #e0442c`).
A DESIGN.md at the folder's root (front matter `colors:`) names tokens too, before any style sheet has them.
A name defined more than once (a light and a dark theme) keeps every value; the first is the one shown.
Drift: two different colours closer than NEAR (distance in RGB), and more font families or sizes than a system
usually holds. The page shows each token as a swatch, so the owner sees the system the code already has.
"""

from __future__ import annotations

import colorsys
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STYLED = {".css", ".scss", ".sass", ".less", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro"}
SHEETS = {".css", ".scss", ".sass", ".less"}
SKIP = {"node_modules", ".git", "dist", "build", ".next", "out", "vendor", ".venv", "coverage"}
NEAR = 14
MOST = {"font families": 3, "font sizes": 8, "radii": 4}
COLOUR = re.compile(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|"
                    r"rgba?\(\s*\d+\s*[,\s]\s*\d+\s*[,\s]\s*\d+\s*(?:[,/]\s*[\d.]+%?\s*)?\)|"
                    r"hsla?\(\s*[\d.]+(?:deg)?\s*[,\s]\s*[\d.]+%\s*[,\s]\s*[\d.]+%\s*(?:[,/]\s*[\d.]+%?\s*)?\)")
ANCHOR = re.compile(r"""\b(?:href|src|xlinkHref|data-target)\s*[=:]\s*\{?\s*["'`]#[^"'`]*["'`]|url\(\s*["']?#[^)]*\)""", re.I)
IDS = re.compile(r"#[\w-]+(?=[\w\s.#:>+~,\[\]\"'=*-]*\{)")          # in a style sheet: a selector, not a value
TOKEN = re.compile(r"(--[\w-]+)\s*:\s*([^;}{]+)")
FAMILY = re.compile(r"font-family\s*:\s*([^;}{\"']+|[\"'][^\"']+[\"'][^;}{]*)", re.I)
SIZE = re.compile(r"font-size\s*:\s*([\d.]+(?:px|rem|em|vw|%))", re.I)
RADIUS = re.compile(r"border-radius\s*:\s*([^;}{]+)", re.I)
FONT = re.compile(r"(?<![\w-])font\s*:\s*([^;}{]*?)([\d.]+(?:px|rem|em|vw|%))(?:\s*/\s*[\w.%]+)?\s+([^;}{]+)", re.I)
JS_FAMILY = re.compile(r"""\bfontFamily\s*[:=]\s*\{?\s*(["'`])(.+?)\1""")
JS_SIZE = re.compile(r"""\bfontSize\s*[:=]\s*\{?\s*["'`]?([\d.]+(?:px|rem|em|vw|%)?)(?![\w.%])""")
JS_RADIUS = re.compile(r"""\bborderRadius\s*[:=]\s*\{?\s*(?:["'`]([^"'`]+)["'`]|([\d.]+)(?![\w.%]))""")


def rgb(value: str) -> tuple | None:
    """A colour as (r, g, b), or None."""
    value = value.strip().lower()
    if value.startswith("#"):
        digits = value[1:]
        if len(digits) == 3:
            digits = "".join(c * 2 for c in digits)
        return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4)) if len(digits) in (6, 8) else None
    if value.startswith("hsl"):
        h, s, l = (float(x) for x in re.findall(r"[\d.]+", value)[:3])
        return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h % 360 / 360, min(l, 100) / 100, min(s, 100) / 100))
    parts = re.findall(r"\d+", value)
    return tuple(min(255, int(x)) for x in parts[:3]) if value.startswith("rgb") and len(parts) >= 3 else None


def canon(value: str) -> str:
    """One spelling per colour: #rrggbb (alpha kept as #rrggbbaa when it is not opaque)."""
    found = rgb(value)
    if not found:
        return value
    alpha = re.search(r"\([^,)]+,[^,)]+,[^,)]+,\s*([\d.]+)(%?)\s*\)|/\s*([\d.]+)(%?)\s*\)", value)
    share = float(alpha[1] or alpha[3]) / (100 if alpha[2] or alpha[4] else 1) if alpha else 1
    tail = f"{round(share * 255):02x}" if share < 1 else ""
    if value.startswith("#") and len(value) == 9 and value[7:].lower() != "ff":
        tail = value[7:].lower()
    return "#" + "".join(f"{c:02x}" for c in found) + tail


def gap(a: str, b: str) -> float:
    one, two = rgb(a), rgb(b)
    return sum((x - y) ** 2 for x, y in zip(one, two)) ** 0.5 if one and two else 999.0


def styled(folder: Path, limit: int = 800) -> list:
    out = []
    for path in sorted(folder.rglob("*")):
        if len(out) >= limit:
            break
        if path.suffix.lower() in STYLED and path.is_file() and not SKIP & set(path.relative_to(folder).parts):
            out.append(path)
    return out


def family(name: str) -> str:
    """One spelling per font list: no quotes, no !important, one space after each comma."""
    name = re.sub(r"!\s*important|[\"'`]", "", name)
    return ", ".join(" ".join(part.split()) for part in name.split(",") if part.strip())


def front(path: Path) -> dict:
    """A DESIGN.md's front matter as nested dicts of strings ({} when there is none). Keys and values only."""
    try:
        block = re.match(r"\ufeff?---[ \t]*\n(.*?)\n---", path.read_text(encoding="utf-8", errors="replace"), re.S)
    except OSError:
        return {}
    top: dict = {}
    open_maps = [(-1, top)]
    for line in block[1].split("\n") if block else []:
        got = re.match(r"""( *)(["']?)([\w.-]+)\2:(?:[ \t]+(?:"([^"]*)"|'([^']*)'|(.*)))?[ \t]*(?:#.*)?$""", line)
        if not got:
            continue
        depth, key, value = len(got[1]), got[3], next((v.strip() for v in got.group(4, 5, 6) if v is not None), "")
        while depth <= open_maps[-1][0]:
            open_maps.pop()
        open_maps[-1][1][key] = value if value else {}
        if not value:
            open_maps.append((depth, open_maps[-1][1][key]))
    return top


def scan(folder: Path) -> dict:
    """Everything the folder's styles use, counted."""
    found = {"colours": Counter(), "tokens": {}, "shades": {}, "unsure": [], "doc": [], "font families": Counter(), "font sizes": Counter(),
             "radii": Counter(), "shadows": 0, "files": 0}
    for path in styled(folder):
        text = path.read_text(encoding="utf-8", errors="replace")
        found["files"] += 1
        text = ANCHOR.sub("", text)
        if path.suffix.lower() in SHEETS:
            text = IDS.sub("", text)
        found["colours"].update(canon(c) for c in COLOUR.findall(text))
        for name, value in TOKEN.findall(text):
            colour = COLOUR.search(value)
            if colour:
                define(found, name, canon(colour.group(0)))
            if not colour or colour.group(0) != re.sub(r"!\s*important", "", value).strip():
                found["unsure"].append(name)
        short = FONT.findall(text)
        px = lambda size: size if re.search(r"[a-z%]$", size) else size + "px"  # noqa: E731
        found["font families"].update(family(f) for f in FAMILY.findall(text) + [f for _, _, f in short] + [f for _, f in JS_FAMILY.findall(text)])
        found["font sizes"].update(SIZE.findall(text) + [size for _, size, _ in short] + [px(size) for size in JS_SIZE.findall(text)])
        found["radii"].update([r.strip() for r in RADIUS.findall(text)] + [said.strip() or px(bare) for said, bare in JS_RADIUS.findall(text)])
        found["shadows"] += len(re.findall(r"box-shadow\s*:", text, re.I))
    named = front(folder / "DESIGN.md").get("colors")
    for key, value in named.items() if isinstance(named, dict) else []:
        if isinstance(value, str) and COLOUR.fullmatch(value) and "--" + key not in found["tokens"]:
            define(found, "--" + key, canon(value))
            found["doc"].append("--" + key)
    return found


def define(found: dict, name: str, colour: str) -> None:
    """A later value of a name (a dark theme) adds to it and never replaces the first."""
    found["tokens"].setdefault(name, colour)
    values = found["shades"].setdefault(name, [])
    if colour not in values:
        values.append(colour)


def drift(found: dict) -> list:
    """Each near-twin colour pair, the rarer one named first, and each count past what a system usually holds."""
    out, seen = [], sorted(found["colours"].items(), key=lambda kv: -kv[1])
    for i, (a, n) in enumerate(seen):
        for b, m in seen[i + 1:]:
            if a[:7] != b[:7] and gap(a, b) < NEAR:
                out.append(f"{b} ({m} use(s)) is a near-twin of {a} ({n}): one colour meant, or two on purpose?")
    out += [f"{len(found[k])} {k} (a system usually holds {most} or fewer): {', '.join(x for x, _ in found[k].most_common(10))}"
            for k, most in MOST.items() if len(found[k]) > most]
    return out


def page(found: dict, title: str) -> str:
    """A one-page design system: tokens as swatches, then every colour in use, then type."""
    named = {v: k for k, v in found["tokens"].items()}
    swatch = lambda colour, label: (f'<div class="s"><i style="background:{colour}"></i><b>{html.escape(label)}</b>'
                                    f'<code>{colour}</code></div>')
    tokens = "".join(swatch(v, k) for k, v in found["tokens"].items()) or "<p>No colour token yet: name one with a custom property.</p>"
    used = "".join(swatch(c, f"{n} use(s)" + (f" = {named[c]}" if c in named else "")) for c, n in found["colours"].most_common())
    fonts = "".join(f'<p style="font-family:{html.escape(f)}">{html.escape(f)} — the quick brown fox ({n})</p>'
                    for f, n in found["font families"].most_common())
    sizes = "".join(f'<p style="font-size:{s}">{s} ({n})</p>' for s, n in found["font sizes"].most_common())
    warn = "".join(f"<li>{html.escape(d)}</li>" for d in drift(found)) or "<li>No drift found.</li>"
    style = ("body{font:15px system-ui;margin:40px;max-width:1100px}.g{display:flex;flex-wrap:wrap;gap:12px}"
             ".s{width:150px}.s i{display:block;height:70px;border-radius:10px;border:1px solid #0002}"
             ".s b,.s code{display:block;font-size:12px}")
    return (f"<!doctype html><meta charset=utf-8><title>{html.escape(title)} design system</title><style>{style}</style>"
            f"<h1>{html.escape(title)}: design system</h1><h2>Drift</h2><ul>{warn}</ul><h2>Tokens</h2><div class=g>{tokens}</div>"
            f"<h2>Every colour in use</h2><div class=g>{used}</div><h2>Fonts</h2>{fonts}<h2>Font sizes</h2>{sizes}")


def main(argv: list) -> int:
    names = [a for a in argv if not a.startswith("--")]
    folder = Path(names[0] if names else ".").resolve()
    found = scan(folder)
    if "--json" in argv:
        print(json.dumps({**found, "drift": drift(found)}, indent=1))
        return 0
    print(f"{found['files']} styled file(s) in {folder.name}/: {len(found['colours'])} colour(s), "
          f"{len(found['tokens'])} colour token(s), {len(found['font families'])} font famil(ies), "
          f"{len(found['font sizes'])} font size(s), {len(found['radii'])} radi(i), {found['shadows']} shadow(s)")
    for name, value in found["tokens"].items():
        print(f"  token {name}: {value}")
    for colour, n in found["colours"].most_common(12):
        print(f"  colour {colour}: {n}")
    for line in drift(found):
        print(f"  DRIFT {line}")
    if "--page" in argv and argv.index("--page") + 1 < len(argv):
        out = Path(argv[argv.index("--page") + 1])
        out.write_text(page(found, folder.name), encoding="utf-8")
        print(f"written: {out} (open it in a browser)")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    (top / "site.css").write_text(":root{--brand:#E0442C;--ink:rgb(17,17,17)}\nh1{color:#e0442c;font-family:'Inter',sans-serif;"
                                  "font-size:48px}\np{color:#111;font-size:16px;border-radius:8px}\n.x{color:#121212}",
                                  encoding="utf-8")
    (top / "node_modules").mkdir()
    (top / "node_modules" / "lib.css").write_text("a{color:#00ff00}", encoding="utf-8")
    found = scan(top)
    bad = ["tokens wrong"] * (found["tokens"] != {"--brand": "#e0442c", "--ink": "#111111"})
    bad += ["spellings not merged"] * (found["colours"]["#e0442c"] != 2 or found["colours"]["#111111"] != 2)
    bad += ["read node_modules"] * ("#00ff00" in found["colours"])
    said = drift(found)
    bad += ["missed the near-twin"] * (not any(d.startswith("#121212") for d in said))
    bad += ["alpha lost"] * (canon("rgba(0,0,0,0.5)") != "#00000080")
    react = kit.sandbox()
    (react / "Card.jsx").write_text('<a href="#add">x</a><b style={{fontSize: 14, fontFamily: "Inter, sans-serif", borderRadius: "6px", '
                                    'color: "hsl(0, 100%, 50%)"}}/><i style={{fontSize: "1.5rem", borderRadius: 8}}/>', encoding="utf-8")
    (react / "a.css").write_text("#add .x, #fab{font: 700 16px/1.5 'Inter', sans-serif;color:rgb(17 17 17 / 50%)}", encoding="utf-8")
    seen = scan(react)
    bad += [f"a React file's sizes or `font:` missed: {dict(seen['font sizes'])}"] * (set(seen["font sizes"]) != {"14px", "1.5rem", "16px"})
    bad += [f"one font counted as {dict(seen['font families'])}"] * (dict(seen["font families"]) != {"Inter, sans-serif": 2})
    bad += [f"a React file's radii missed: {dict(seen['radii'])}"] * (set(seen["radii"]) != {"6px", "8px"})
    bad += [f"hsl or a spaced rgb missed, or an anchor or an id taken for a colour: {dict(seen['colours'])}"] * (
        set(seen["colours"]) != {"#ff0000", "#11111180"})
    out = page(found, "t")
    bad += ["page lacks a swatch"] * ("background:#e0442c" not in out or "--brand" not in out)
    themed = kit.sandbox()
    (themed / "t.css").write_text(":root{--bg:#fbfaf7}\n@media (prefers-color-scheme:dark){:root{--bg:#171614}}", encoding="utf-8")
    (themed / "DESIGN.md").write_text('---\nname: x\ncolors:\n  # brand\n  ink: "#0d253d"\n  bg: "#000000"\n'
                                      'typography:\n  body:\n    fontSize: 16px\n---\n## Colors\n', encoding="utf-8")
    got = scan(themed)
    bad += [f"the dark value overwrote the light one: {got['tokens']}"] * (got["tokens"].get("--bg") != "#fbfaf7")
    bad += ["a theme's value is gone"] * (got.get("shades", {}).get("--bg") != ["#fbfaf7", "#171614"])
    bad += [f"DESIGN.md not read: {got['tokens']}"] * (got["tokens"].get("--ink") != "#0d253d" or got.get("doc") != ["--ink"])
    return kit.report("index.design", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:])
