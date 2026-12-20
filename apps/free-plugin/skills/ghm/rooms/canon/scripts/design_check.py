"""Check a design file against its canon, by code: colours, fonts, canvas size, smallest text. Stdlib only, plus
Pillow for `colors` (preinstalled in the claude.ai sandbox).

    python design_check.py check design.svg [--canon CANON.md] [--palette "#111111,#B6FF3B"] [--fonts "Bebas Neue,Inter"]
                                            [--size 1080x1350] [--min-text 14]
    python design_check.py colors moodboard.png [--n 6]     the main colours of an image as hex, most used first
    python design_check.py shots shotlist.md [--length 6:00] [--fps 30]   timecodes in order: no gaps, overlaps
    python design_check.py --selftest

`check` reads SVG or HTML (an artifact saved as a file works). With --canon it takes the palette (every hex in
## Look), the fonts (## Look, key `type` or `fonts`: names before any size) and the size (## Work, `size`, WxH).
Flags given on the command line win. Prints DESIGN OK or one line per problem; exit 1 on problems.
`shots` reads every line with a time range (0:00-0:03, 00:01:02.5 to 00:01:05, 00:00:01:12-00:00:02:00 with
frames): a CANON.md Shots list, a markdown table or a script. Each shot must start where the last ended; with
--length the last must end there. Prints SHOTS OK (count, total) or one line per problem.
"""
from __future__ import annotations

import html
import re
import sys
import tempfile
from pathlib import Path

HEX = re.compile(r"(?<![\w&])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
NOT_COLOUR = re.compile(r"(?:href|xlink:href|id|class)\s*=\s*[\"'][^\"']*[\"']|url\(\s*[\"']?#[^)]*\)", re.I)
RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)")
NAMED = {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
         "yellow": "#ffff00", "gray": "#808080", "grey": "#808080", "orange": "#ffa500", "purple": "#800080"}
GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "inherit", "initial", "ui-sans-serif",
           "ui-serif", "-apple-system", "blinkmacsystemfont", "segoe ui", "arial", "helvetica", "helvetica neue",
           "roboto", "times new roman", "georgia"}


def norm(h: str) -> str:
    """#rgb, #rgba, #rrggbb, #rrggbbaa -> #rrggbb (alpha is dropped: the hue is what the canon fixes)."""
    h = h.lower().lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h[:3])
    return "#" + h[:6]


def rgb(h: str) -> tuple[int, int, int]:
    h = norm(h)
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def dist(a: str, b: str) -> float:
    (r1, g1, b1), (r2, g2, b2) = rgb(a), rgb(b)
    rm = (r1 + r2) / 2  # "redmean" weighted distance: close to what eyes see, no colour library needed
    return ((2 + rm / 256) * (r1 - r2) ** 2 + 4 * (g1 - g2) ** 2 + (2 + (255 - rm) / 256) * (b1 - b2) ** 2) ** 0.5


def strip_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->|/\*.*?\*/", "", text, flags=re.S)


def colours_in(text: str) -> set[str]:
    text = NOT_COLOUR.sub("", html.unescape(strip_comments(text)))
    found = {norm(m.group(0)) for m in HEX.finditer(text)}
    found |= {"#%02x%02x%02x" % tuple(int(x) for x in m.groups()) for m in RGB.finditer(text)}
    for m in re.finditer(r"(?:fill|stroke|stop-color|color|background(?:-color)?)\s*[:=]\s*[\"']?([a-z]+)\b", text, re.I):
        if m.group(1).lower() in NAMED:
            found.add(NAMED[m.group(1).lower()])
    return found


def style_texts(text: str) -> list[str]:
    """Where fonts are set: style="..." and font-family="..." attribute values, <style> blocks, or plain CSS."""
    text = strip_comments(text)
    if "<" not in text:
        return [html.unescape(text)]
    parts = [m.group(2) for m in re.finditer(r"\b(style|font)\s*=\s*\"([^\"]*)\"", text, re.I)]
    parts += [m.group(2) for m in re.finditer(r"\b(style|font)\s*=\s*'([^']*)'", text, re.I)]
    parts += ["font-family:" + m.group(2) for m in re.finditer(r"\bfont-family\s*=\s*([\"'])(.*?)\1", text, re.I)]
    parts += re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.I | re.S)
    return [html.unescape(x) for x in parts]


def fonts_in(text: str) -> set[str]:
    out = set()
    for css in style_texts(text):
        lists = [m.group(1) for m in re.finditer(r"font-family\s*:\s*([^;}]+)", css, re.I)]
        # the font shorthand: font: [style] [weight] size[/line-height] family, family
        lists += [m.group(1) for m in re.finditer(r"(?<![\w-])font\s*:\s*[^;}]*?\d+(?:\.\d+)?(?:px|pt|em|rem|%)(?:/\S+)?\s+([^;}]+)", css, re.I)]
        for found in lists:  # only the first family of a stack is the design's font; the rest are fallbacks
            name = found.split(",")[0].strip().strip("\"'").strip()
            if name and name.lower() not in GENERIC and not name.startswith("var("):
                out.add(name)
    return out


def font_sizes(text: str) -> list[float]:
    text = strip_comments(text)
    sizes = [float(x) for x in re.findall(r"font-size\s*[:=]\s*[\"']?(\d+(?:\.\d+)?)(?:px)?(?=[\"';\s},]|$)", text)]
    sizes += [float(x) for x in re.findall(r"(?<![\w-])font\s*:\s*[^;}\"]*?(\d+(?:\.\d+)?)px", text)]
    return sizes


def canvas(text: str) -> tuple[float, float] | None:
    m = re.search(r"<svg\b[^>]*>", text, re.I | re.S)
    if m:
        tag = m.group(0)
        w = re.search(r"\bwidth=[\"'](\d+(?:\.\d+)?)", tag)
        h = re.search(r"\bheight=[\"'](\d+(?:\.\d+)?)", tag)
        if w and h:
            return float(w.group(1)), float(h.group(1))
        vb = re.search(r"viewBox=[\"'][\d.\s,-]*?(\d+(?:\.\d+)?)[\s,]+(\d+(?:\.\d+)?)[\"']", tag)
        if vb:
            return float(vb.group(1)), float(vb.group(2))
    return None


def from_canon(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    sec, look, work = "", [], []
    for ln in text.splitlines():
        if ln.startswith("## "):
            sec = ln[3:].strip()
        elif sec == "Look":
            look.append(ln)
        elif sec == "Work":
            work.append(ln)
    out: dict[str, object] = {"palette": sorted({norm(m.group(0)) for m in HEX.finditer("\n".join(look))})}
    fonts = []
    for ln in look:
        m = re.match(r"\s*[-*]\s*(type|fonts?|typeface)\s*:\s*(.+)", ln, re.I)
        if m:
            for part in re.split(r",|;|\band\b|\+", m.group(2)):
                name = re.sub(r"\(.*?\)|\b\d.*$|\b(headline|headlines|title|titles|body|caption|captions|for|bold|regular|light|italic)\b", "", part, flags=re.I).strip(" :-")
                if name:
                    fonts.append(name)
    out["fonts"] = fonts
    for ln in work:
        m = re.search(r"\bsize\s*:\s*.*?(\d{2,5})\s*[x×]\s*(\d{2,5})", ln, re.I)
        if m:
            out["size"] = (float(m.group(1)), float(m.group(2)))
    return out


def check(text: str, palette: list[str], fonts: list[str], size: tuple[float, float] | None,
          min_text: float = 0, tolerance: float = 30) -> list[str]:
    bad = []
    if palette:
        allowed = [norm(p) for p in palette]
        for c in sorted(colours_in(text)):
            near = min(allowed, key=lambda a: dist(a, c))
            if dist(near, c) > tolerance:
                bad.append(f"COLOUR  {c} is not in the palette (nearest {near})")
    if fonts:
        allowed_f = {f.lower() for f in fonts}
        for f in sorted(fonts_in(text)):
            if f.lower() not in allowed_f:
                bad.append(f"FONT  '{f}' is not in the canon's type ({', '.join(fonts)})")
        used = {f.lower() for f in fonts_in(text)}
        outlined = "<svg" in text.lower() and "<text" not in text.lower()  # type turned to paths for print
        if not used and not outlined:
            bad.append("FONT  no font-family set: the canon's fonts are not used")
    if size:
        got = canvas(text)
        if not got:
            bad.append(f"SIZE  no width/height or viewBox on <svg>; want {size[0]:g}x{size[1]:g}")
        elif abs(got[0] / got[1] - size[0] / size[1]) > 0.01:
            bad.append(f"SIZE  canvas {got[0]:g}x{got[1]:g} is not the canon's {size[0]:g}x{size[1]:g} shape")
    if min_text:
        small = [s for s in font_sizes(text) if s < min_text]
        if small:
            bad.append(f"TEXT  {len(small)} text size(s) under {min_text:g}px (smallest {min(small):g}px)")
    return bad


def main_colours(path: Path, n: int) -> str:
    try:
        from PIL import Image
    except ImportError:
        return "needs Pillow: pip install pillow"
    img = Image.open(path).convert("RGB")
    img.thumbnail((200, 200))
    q = img.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    return "\n".join(f"#{pal[i * 3]:02x}{pal[i * 3 + 1]:02x}{pal[i * 3 + 2]:02x}  {100 * c / total:.0f}%" for c, i in counts[:n])


TC = r"\d{1,2}(?::\d{2}){1,3}(?:\.\d+)?"
SHOT = re.compile(rf"({TC})\s*(?:-|–|—|→|->|\bto\b)\s*({TC})")


def seconds(tc: str, fps: float = 30) -> float:
    parts = tc.split(":")
    frames = float(parts.pop()) / fps if len(parts) == 4 else 0.0  # HH:MM:SS:FF
    total = 0.0
    for part in parts:
        total = total * 60 + float(part)
    return total + frames


def shots(text: str, length: float | None = None, fps: float = 30) -> tuple[list[str], int, float]:
    """(problems, shot count, end of the last shot). A shot list is in time order with no gaps and no overlaps."""
    bad, end, n = [], None, 0
    for no, line in enumerate(text.splitlines(), 1):
        m = SHOT.search(line)
        if not m:
            continue
        a, b = seconds(m.group(1), fps), seconds(m.group(2), fps)
        n += 1
        bad += [f"line {no}: ends before it starts ({m.group(1)} to {m.group(2)})"] * (b <= a)
        if end is not None and abs(a - end) > 1e-6:
            bad.append(f"line {no}: {'gap' if a > end else 'overlap'} of {abs(a - end):g}s after the shot before (it ended at {end:g}s)")
        end = b
    if not n:
        bad.append("no time ranges found (want lines like `01: 0:00-0:03 | wide, taxi enters`)")
    elif length is not None and abs((end or 0) - length) > 1e-6:
        bad.append(f"the last shot ends at {end:g}s; the length is {length:g}s ({'short' if (end or 0) < length else 'over'} by {abs((end or 0) - length):g}s)")
    return bad, n, end or 0.0


def selftest() -> int:
    f = []
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350"><rect fill="#111" width="1080" height="1350"/>'
           '<text style="font-family: \'Bebas Neue\', sans-serif; font-size: 120px" fill="#B6FF3B">VELVET</text>'
           '<text font-family="Inter" font-size="18" fill="#b5fe3c">The Lark</text></svg>')
    f += ["clean design flagged: " + "; ".join(check(svg, ["#111111", "#B6FF3B"], ["Bebas Neue", "Inter"], (1080, 1350), 14))] * bool(
        check(svg, ["#111111", "#B6FF3B"], ["Bebas Neue", "Inter"], (1080, 1350), 14))
    off = svg.replace("#b5fe3c", "#ff00aa").replace("Inter", "Comic Sans MS").replace('font-size="18"', 'font-size="9"')
    got = check(off, ["#111111", "#B6FF3B"], ["Bebas Neue", "Inter"], (1080, 1080), 14)
    for kind in ("COLOUR", "FONT", "SIZE", "TEXT"):
        f += [f"missed {kind}"] * (not any(x.startswith(kind) for x in got))
    f += ["rgb() not read"] * ("#b6ff3b" not in colours_in("color: rgb(182, 255, 59)"))
    f += ["font shorthand not read"] * (fonts_in('<text style="font: 700 48px &quot;Bebas Neue&quot;, sans-serif">') != {"Bebas Neue"})
    f += ["entity in font list"] * (fonts_in('style="font-family: &quot;Bebas Neue&quot;, Impact"') != {"Bebas Neue"})
    f += ["outlined type flagged"] * bool(check('<svg><path d="M0 0h9v9z" fill="#111111"/></svg>', [], ["Inter"], None))
    f += ["missing font not flagged"] * (not check('<svg><text>x</text></svg>', [], ["Inter"], None))
    f += ["fallback font flagged"] * bool(check('<text font-family="\'Bebas Neue\', Impact, sans-serif">x</text>', [], ["Bebas Neue"], None))
    f += ["css font-size before } missed"] * (font_sizes("<style>.t{font-size:9px}</style>") != [9.0])
    f += ["href read as a colour"] * bool(colours_in('<a href="#bad"><use xlink:href="#abc"/><rect fill="url(#fade)"/></a>'))
    f += ["8-digit hex missed"] * (colours_in('fill="#11223380"') != {"#112233"})
    f += ["viewBox not read"] * (canvas('<svg viewBox="0 0 1920 1080">') != (1920, 1080))
    good = "## Shots\n- 01: 0:00-0:03 | wide\n- 02: 0:03-0:07.5 | close\n| 03 | 00:00:07.5 to 00:00:10 | end |\n"
    f += [f"clean shots flagged: {shots(good, 10)[0]}"] * bool(shots(good, 10)[0])
    got = shots("01: 0:00-0:03\n02: 0:04-0:06\n03: 0:05-0:05\n", 8)[0]
    for word in ("gap of 1s", "overlap of 1s", "ends before it starts", "short by 3s"):
        f += [f"shots missed: {word}"] * (not any(word in x for x in got))
    f += ["frames misread"] * (seconds("00:00:01:15", 30) != 1.5)
    f += ["no shots not flagged"] * (not shots("just words")[0])
    tmp = Path(tempfile.mkdtemp()) / "CANON.md"  # the skill folder may be read-only in the sandbox
    try:
        tmp.write_text("# CANON\n## Work\n- size: 1080x1350 px poster\n## Look\n- palette: black #111111, acid #B6FF3B\n"
                       "- type: Bebas Neue (headlines), Inter 16px body\n", encoding="utf-8")
        c = from_canon(tmp)
        f += [f"canon read: {c}"] * (c.get("palette") != ["#111111", "#b6ff3b"] or c.get("fonts") != ["Bebas Neue", "Inter"]
                                     or c.get("size") != (1080, 1350))
    finally:
        tmp.unlink(missing_ok=True)
    print("\n".join(f) or "DESIGN CHECK SELFTEST OK")
    return 1 if f else 0


def read_flags(argv: list[str]) -> dict[str, str]:
    names = ("--canon", "--palette", "--fonts", "--size", "--min-text", "--n", "--length", "--fps")
    out = {}
    for i, a in enumerate(argv):
        if a in names:
            if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
                raise ValueError(f"{a} needs a value")
            out[a] = argv[i + 1]
    return out


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    try:
        fl = read_flags(argv)
        if len(argv) < 2 or not Path(argv[1]).is_file():
            print(f"no file: {argv[1] if len(argv) > 1 else '(none given)'}. Save the design (SVG or HTML) to a file first.")
            return 2
        if argv[0] == "colors":
            print(main_colours(Path(argv[1]), int(fl.get("--n", "6"))))
            return 0
        if argv[0] == "shots":
            fps = float(fl.get("--fps", "30"))
            length = seconds(fl["--length"], fps) if ":" in fl.get("--length", "") else (float(fl["--length"]) if "--length" in fl else None)
            bad, n, end = shots(Path(argv[1]).read_text(encoding="utf-8", errors="replace"), length, fps)
            print("\n".join(bad) or f"SHOTS OK ({n} shots, {end:g}s)")
            return 1 if bad else 0
        if argv[0] != "check":
            print(__doc__)
            return 2
        spec: dict[str, object] = {}
        if "--canon" in fl:
            if not Path(fl["--canon"]).is_file():
                print(f"no file: {fl['--canon']} (the CANON.md to check against)")
                return 2
            spec = from_canon(Path(fl["--canon"]))
        if "--palette" in fl:
            spec["palette"] = [p.strip() for p in fl["--palette"].split(",") if p.strip()]
        if "--fonts" in fl:
            spec["fonts"] = [p.strip() for p in fl["--fonts"].split(",") if p.strip()]
        if "--size" in fl:
            m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*", fl["--size"])
            if not m:
                raise ValueError("--size is WIDTHxHEIGHT, e.g. 1080x1350")
            spec["size"] = (float(m.group(1)), float(m.group(2)))
        if not re.fullmatch(r"\d+(?:\.\d+)?", fl.get("--min-text", "0")):
            raise ValueError("--min-text is a number of px, e.g. 14")
        min_text = float(fl.get("--min-text", "0"))
    except ValueError as e:
        print(f"design_check: {e}")
        return 2
    text = Path(argv[1]).read_text(encoding="utf-8", errors="replace")
    bad = check(text, list(spec.get("palette", [])), list(spec.get("fonts", [])), spec.get("size"), min_text)  # type: ignore[arg-type]
    print("\n".join(bad) or "DESIGN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
