"""An indra memory file loaded in parts, and held to its form by code. Installed by memory.indra as
.claude/hooks/indra.py. Standard library only. No model.

    python indra.py check <file>          # exit 1 and one line a fault; notes do not fail
    python indra.py load <file>           # L0 and L1 only: what is always loaded
    python indra.py page <file> <id>      # one L2 section, by its id
    (as a SessionStart hook: `python indra.py load <file>`; the text is the same at every start)

The form is the indra language's (workshop/vaults/languages/indra.md in GithubMaster): L0, one line, what this is
and where it stands; L1, one line a decision or rule, each tagged `[id]`, ending in `index:` with the ids of the
L2 sections; L2, the details, one section an id. A layer starts at a line that begins with `L0`, `L1` or `L2`
(after `#` marks, if any); an L2 section starts at a line that begins with `[id]` (after `#` marks, if any).

`check` faults what a reader, or the loader, would get wrong:
    no L0, or an L0 that is not one line          an L1 line that has no [id] (tables, `index:` and `term:` lines pass)
    an id that stands on two L1 lines             two ids one character apart (`cost` and `costs`)
    an id in `index:` with no L2 section          an L2 section the index does not name
    a `was ... until` with no `because` on its line        a relative date (next week, yesterday, tomorrow, last month)
and notes, without failing: an L2 section over 40 lines (indra: give it its own file).
What it cannot check: whether a value is true, whether a because is a real reason, whether a date is right.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

LAYER = re.compile(r"\s*#*\s*(L[0-3])\b[^:\n]*:?\s*(.*)")
SECTION = re.compile(r"\s*#*\s*\[([^\]]+)\]\s*(.*)")
RELATIVE = re.compile(r"\b(next|last) (week|month|year)\b|\b(yesterday|tomorrow|today)\b", re.I)
BIG = 40


def read(text: str) -> dict:
    """{"L0": [lines], "L1": [lines], "L2": {id: [lines]}, "order": [ids], "stray": [L2 lines before any section]}."""
    out, layer, section = {"L0": [], "L1": [], "L2": {}, "order": [], "stray": [], "seen": []}, None, None
    for line in text.lstrip("﻿").replace("\r\n", "\n").split("\n"):
        head = LAYER.match(line)
        if head and (line.lstrip("# ").startswith(head.group(1))):
            layer, section, rest = head.group(1), None, head.group(2).strip()
            out["seen"].append(layer)
            if rest and layer in ("L0", "L1"):
                out[layer].append(rest)
            continue
        if not line.strip() or layer is None:
            continue
        if layer in ("L0", "L1"):
            out[layer].append(line.strip())
        elif layer == "L2":
            mark = SECTION.match(line)
            if mark:
                section = mark.group(1).strip()
                out["L2"].setdefault(section, [])
                out["order"].append(section)
                if mark.group(2).strip():
                    out["L2"][section].append(mark.group(2).strip())
            elif section is None:
                out["stray"].append(line.strip())
            else:
                out["L2"][section].append(line.rstrip())
    return out


def near(one: str, other: str) -> bool:
    """One character apart: one changed, one added or one left out."""
    if one == other or abs(len(one) - len(other)) > 1:
        return False
    if len(one) == len(other):
        return sum(a != b for a, b in zip(one, other)) == 1
    short, long = sorted((one, other), key=len)
    return any(short == long[:i] + long[i + 1:] for i in range(len(long)))


def check(text: str) -> tuple[list[str], list[str]]:
    """(faults, notes)."""
    book, faults, notes = read(text), [], []
    faults += [f"no {layer} layer" for layer in ("L0", "L1") if layer not in book["seen"]]
    faults += [f"two {layer} layers" for layer in ("L0", "L1", "L2") if book["seen"].count(layer) > 1]
    if "L0" in book["seen"] and len(book["L0"]) != 1:
        faults.append(f"L0 is {len(book['L0'])} lines, not one")
    ids, index = [], None
    for line in book["L1"]:
        mark = SECTION.match(line)
        if mark:
            ids.append(mark.group(1).strip())
            if re.search(r"\bwas\b.*\buntil\b", line) and not re.search(r"\bbecause\b", line):
                faults.append(f"[{ids[-1]}] has a `was ... until` with no `because` on its line")
        elif line.lower().startswith("index:"):
            index = line.split(":", 1)[1].split()
        elif not (line.startswith("|") or "|" in line or re.match(r"(term|default|legend)\b", line, re.I)):
            faults.append(f"an L1 line has no [id]: {line[:70]}")
        if RELATIVE.search(line):
            faults.append(f"a relative date (`{RELATIVE.search(line).group(0)}`) in L1: {line[:70]}")
    faults += [f"[{name}] stands on {ids.count(name)} L1 lines: one current value a fact" for name in sorted(set(ids)) if ids.count(name) > 1]
    names = sorted(set(ids) | set(book["L2"]))
    faults += [f"[{a}] and [{b}] are one character apart" for n, a in enumerate(names) for b in names[n + 1:] if near(a, b)]
    if book["L2"] or index is not None:
        listed = index or []
        faults += ["L2 has sections and L1 has no `index:` line"] * (index is None)
        faults += [f"`index:` names {name}, which has no L2 section" for name in listed if name not in book["L2"]]
        faults += [f"L2 section [{name}] is not in `index:`" for name in book["order"] if index is not None and name not in listed]
    faults += [f"L2 section [{name}] appears {book['order'].count(name)} times" for name in sorted(set(book["order"])) if book["order"].count(name) > 1]
    faults += [f"L2 has {len(book['stray'])} lines before any [id] section"] * bool(book["stray"])
    notes += [f"L2 section [{name}] is {len(lines)} lines, over {BIG}: indra gives such a section its own file"
              for name, lines in book["L2"].items() if len(lines) > BIG]
    return faults, notes


def load(text: str) -> str:
    """L0 and L1, as written, and nothing of L2: what a session always carries."""
    kept, layer = [], None
    for line in text.lstrip("﻿").replace("\r\n", "\n").split("\n"):
        head = LAYER.match(line)
        if head and line.lstrip("# ").startswith(head.group(1)):
            layer = head.group(1)
        if layer in ("L0", "L1"):
            kept.append(line.rstrip())
    return "\n".join(kept).strip("\n") + "\n"


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="an indra memory file: checked, loaded in parts")
    sub = ap.add_subparsers(dest="verb", required=True)
    for verb in ("check", "load", "page"):
        one = sub.add_parser(verb)
        one.add_argument("file", type=Path)
        if verb == "page":
            one.add_argument("id")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not a.file.is_file():
        print(f"REFUSED: not a file: {a.file}")
        return 2
    text = a.file.read_text(encoding="utf-8-sig")
    if a.verb == "load":
        print(load(text), end="")
        print(f"(L2 is not loaded. One section: python .claude/hooks/indra.py page {a.file.as_posix()} <id>)")
        return 0
    if a.verb == "page":
        book = read(text)
        if a.id.strip("[]") not in book["L2"]:
            print(f"not in memory: {a.file} has no L2 section [{a.id.strip('[]')}]. It has: {' '.join(book['order']) or 'none'}")
            return 1
        print(f"[{a.id.strip('[]')}]\n" + "\n".join(book["L2"][a.id.strip("[]")]))
        return 0
    faults, notes = check(text)
    for line in faults + ["note: " + note for note in notes]:
        print(line)
    print(f"{a.file}: " + (f"{len(faults)} faults" if faults else "indra form holds") + f", {len(notes)} notes")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
