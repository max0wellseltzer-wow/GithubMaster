#!/usr/bin/env python3
"""Text the page's own CSS makes hard to read: a rule that sets both `color` and `background` under WCAG AA (4.5:1).

    python apps/modular/page/contrast.py [CSS ...]     default: the .css files beside it; exit 1 when a rule fails
    python apps/modular/page/contrast.py --selftest

Reads one rule at a time: hex colours and `var(--x)` names are not resolved across rules, so it is silent on those.
Every stop of a gradient is checked. Text of 24px or more needs 3:1. Standard library only.
"""
import pathlib
import re
import sys

HEX = r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F])"   # 4 and 8 digit colours are see-through: not judged
RULE = re.compile(r"([^{}]*)\{([^{}]*)\}")


def light(colour):
    h = colour[1:]
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    parts = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    low, high = sorted((light(a), light(b)))
    return (high + 0.05) / (low + 0.05)


def faults(css):
    """[(selector, text colour, background, ratio)] for each rule under the floor."""
    out = []
    for sel, body in RULE.findall(re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
        fg = re.findall(rf"(?<![-\w])color\s*:\s*({HEX})", body)
        bg = re.findall(r"(?<![-\w])background(?:-color)?\s*:([^;]+)", body)
        if not (fg and bg):
            continue
        size = re.findall(r"(?<![-\w])font(?:-size)?\s*:[^;]*?(\d+(?:\.\d+)?)px", body)
        floor = 3 if size and float(size[-1]) >= 24 else 4.5
        worst = min(((ratio(fg[-1], stop), stop) for stop in re.findall(HEX, bg[-1])), default=None)
        if worst and worst[0] < floor:
            out.append((" ".join(sel.split()), fg[-1], worst[1], round(worst[0], 2)))
    return out


def selftest():
    bad = []
    for css, n in ((".go{background:linear-gradient(#ff5a4e,#e22a1f);color:#fff}", 1), (".a{color:#fff;background:#12a765}", 1),
                   (".a{color:#000;background:#fff}", 0), (".big{font:700 28px/1 x;color:#fff;background:#ff5a4e}", 0),
                   (".a{border-color:#fff;background:#fff}", 0), (".a{color:#fff;background:#0004}", 0),
                   ("@media(x){.a{color:#777;background:#888}}", 1), ("/* .a{color:#fff;background:#fff} */", 0)):
        if len(faults(css)) != n:
            bad.append(f"{css}: {faults(css)}")
    here = pathlib.Path(__file__).resolve().parent
    bad += [f"{f.name}: {x}" for f in sorted(here.glob("*.css")) for x in faults(f.read_text(encoding="utf-8"))]
    print("\n".join(bad) if bad else "contrast selftest OK")
    return 1 if bad else 0


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    files = [pathlib.Path(a) for a in argv] or sorted(pathlib.Path(__file__).resolve().parent.glob("*.css"))
    found = [f"{f}: {s}: {fg} on {bg} is {r}:1" for f in files for s, fg, bg, r in faults(f.read_text(encoding="utf-8"))]
    print("\n".join(found + [f"contrast: {len(found)} rule(s) under WCAG AA"]))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
