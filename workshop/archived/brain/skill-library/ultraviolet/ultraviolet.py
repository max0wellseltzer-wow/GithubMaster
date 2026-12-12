"""ultraviolet - find marks invisible in normal reading (backs ultraviolet).

    python ultraviolet.py --selftest
    python ultraviolet.py <file|text> [--json]
Finds zero-width and bidi control characters, non-breaking and exotic spaces, homoglyph letters (Cyrillic/Greek/
fullwidth look-alikes inside otherwise Latin words), trailing whitespace, mixed line endings (CRLF / LF / CR), and lines
indented with both tabs and spaces. Files are read raw (newline="") so line endings survive.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import as_path, PROBES, load_subject, report, run_cli, view  # noqa: E402

NAME = "ultraviolet"
ZERO = {"​": "ZERO WIDTH SPACE", "‌": "ZWNJ", "‍": "ZWJ", "⁠": "WORD JOINER", "﻿": "BOM/ZWNBSP",
        "­": "SOFT HYPHEN", "‎": "LRM", "‏": "RLM", "‪": "LRE", "‫": "RLE", "‬": "PDF",
        "‭": "LRO", "‮": "RLO", "⁦": "LRI", "⁧": "RLI", "⁨": "FSI", "⁩": "PDI"}
SPACES = {" ", " ", " ", " ", " ", "　", " ", " "}
_WORDISH = re.compile(r"[^\W\d_]+", re.U)


def _raw(subject):
    if (p := as_path(subject)) is not None and p.is_file():
        with open(str(subject), encoding="utf-8", errors="replace", newline="") as fh:
            return fh.read()
    k, v = load_subject(subject, "text")
    if not isinstance(v, str):
        raise ValueError("ultraviolet reads text or code")
    return v


def _homoglyphs(line):
    out = []
    for m in _WORDISH.finditer(line):
        w = m.group()
        latin = sum(c.isascii() for c in w)
        for j, c in enumerate(w):
            if not c.isascii() and latin >= 1:
                nm = unicodedata.name(c, "?")
                if any(s in nm for s in ("CYRILLIC", "GREEK", "FULLWIDTH")):
                    out.append((m.start() + j, c, nm, w))
    return out


def apply(subject, kind=None, **opts) -> dict:
    if kind not in (None, "text", "code") or isinstance(subject, (list, tuple, dict)):
        raise ValueError("ultraviolet reads raw text or code, not structured data")
    raw = _raw(subject)
    if not raw.strip():
        raise ValueError("ultraviolet needs non-empty text")
    ends = {"CRLF": raw.count("\r\n")}
    ends["CR"] = raw.count("\r") - ends["CRLF"]
    ends["LF"] = raw.count("\n") - ends["CRLF"]
    f, counts = [], {"zero-width": 0, "odd-space": 0, "homoglyph": 0, "trailing": 0, "tab-space-mix": 0}
    for ln, line in enumerate(re.split(r"\r\n|\r|\n", raw), 1):
        for col, c in enumerate(line, 1):
            if c in ZERO:
                counts["zero-width"] += 1
                f.append({"what": f"line {ln} col {col}: invisible U+{ord(c):04X} {ZERO[c]}", "type": "zero-width"})
            elif c in SPACES:
                counts["odd-space"] += 1
                f.append({"what": f"line {ln} col {col}: U+{ord(c):04X} {unicodedata.name(c, '?')} looks like a space", "type": "odd-space"})
        for col, c, nm, w in _homoglyphs(line):
            counts["homoglyph"] += 1
            f.append({"what": f"line {ln} col {col + 1}: '{c}' {nm} hiding in the word '{w}'", "type": "homoglyph"})
        trail = len(line) - len(line.rstrip(" \t"))
        if trail:
            counts["trailing"] += 1
            f.append({"what": f"line {ln}: {trail} trailing whitespace char(s)", "type": "trailing"})
        lead = line[:len(line) - len(line.lstrip(" \t"))]
        if " " in lead and "\t" in lead:
            counts["tab-space-mix"] += 1
            f.append({"what": f"line {ln}: indent mixes tabs and spaces", "type": "tab-space-mix"})
    used = [k for k, v in ends.items() if v]
    if len(used) > 1:
        f.insert(0, {"what": "mixed line endings " + ", ".join(f"{k} x{ends[k]}" for k in used), "type": "line-endings"})
    total = sum(counts.values()) + (len(used) > 1)
    summ = "no invisible marks" if not total else f"{total} invisible mark(s): " + ", ".join(f"{k} {v}" for k, v in counts.items() if v)
    return view(NAME, "text", f, summ + (" + mixed line endings" if len(used) > 1 else ""), marks=total,
                line_endings=ends, **{k.replace("-", "_"): v for k, v in counts.items()})


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text is clean: 0 invisible marks"] = p["stats"]["marks"] == 0
    ok["planted zero-width space found at line 1 col 4"] = any("col 4" in x["what"] and "200B" in x["what"] for x in apply("abc​def")["findings"])
    h = apply("the pаssword field")
    ok["planted Cyrillic a inside 'password' is a homoglyph"] = h["stats"]["homoglyph"] == 1
    ok["pure Cyrillic word is not flagged as a homoglyph"] = apply("привет world")["stats"]["homoglyph"] == 0
    m = apply("one\r\ntwo\nthree  \n\t  four\nx y")
    ok["planted CRLF+LF mix, trailing spaces, tab-space indent and NBSP all found"] = (
        m["stats"]["line_endings"]["CRLF"] == 1 and m["stats"]["trailing"] == 1 and m["stats"]["tab_space_mix"] == 1
        and m["stats"]["odd_space"] == 1 and m["findings"][0]["type"] == "line-endings")
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
