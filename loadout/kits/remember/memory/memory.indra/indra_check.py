"""Is this memory file in indra form? Exit 0 when it is; else one line a fault and exit 1. Also loads it in parts.

    python indra_check.py <memory file> [<memory file> ...]     # the check (the gate runs this)
    python indra_check.py load <memory file>                    # L0 and L1 only: what is always loaded
    python indra_check.py page <memory file> <id>               # one L2 section, by its id

Checked, from the indra page of Max's languages: L0 is one line; every L1 line carries an [id] and no id is used
twice (one current value a fact); no two ids one character apart (`cost` and `costs`); no relative date (next week,
yesterday) in L1, which goes stale; a line that keeps an old value says `was ... until DATE because WHY`; L1 ends
with `index:` naming the L2 sections; every name there has a section and every section is named, once; no L2 line
before the first [id] section; every @id points at an id that exists; no L2 section runs past 40 lines without a file
of its own. Standard library only. No model.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

LAYER = re.compile(r"^#{0,3}\s*(L[0-3])\b")
TAG = re.compile(r"^\[([^\]\s]+)\]")
SECTION = re.compile(r"^#{0,4}\s*\[([^\]\s]+)\]")
RELATIVE = re.compile(r"\b(next|last) (week|month|year)\b|\b(yesterday|tomorrow|today)\b", re.I)
BIG = 40


def near(one: str, other: str) -> bool:
    """One character apart: one changed, one added or one left out."""
    if one == other or abs(len(one) - len(other)) > 1:
        return False
    if len(one) == len(other):
        return sum(a != b for a, b in zip(one, other)) == 1
    short, long = sorted((one, other), key=len)
    return any(short == long[:i] + long[i + 1:] for i in range(len(long)))


def parse(text: str) -> dict:
    """{"layers": {"L0": [lines], ...}, "sections": {id: [lines, its [id] line first]}, "order": [ids], "stray": [lines]}."""
    layers, here = {}, None
    for line in text.splitlines():
        found = LAYER.match(line)
        if found:
            here = found[1]
            rest = line[found.end():].split(":", 1)[1].strip() if ":" in line[found.end():] else ""
            layers[here] = [rest] if rest else []        # `L0 bindu: the one line` on the layer's own line
        elif here and line.strip():
            layers[here].append(line.rstrip())
    sections, order, stray, now = {}, [], [], None
    for line in layers.get("L2", []):
        head = SECTION.match(line)
        if head:
            now = head[1]
            order.append(now)
            sections.setdefault(now, []).append(line)
        elif now is None:
            stray.append(line)
        else:
            sections[now].append(line)
    return {"layers": layers, "sections": sections, "order": order, "stray": stray}


def faults(text: str) -> list[str]:
    book = parse(text)
    layers, sections, order = book["layers"], book["sections"], book["order"]
    out = [f"no {name} layer" for name in ("L0", "L1", "L2") if name not in layers]
    if out:
        return out
    if len(layers["L0"]) != 1:
        out.append(f"L0 is {len(layers['L0'])} lines; it is one line")
    ids, index = [], None
    for line in layers["L1"]:
        if line.startswith("index:"):
            index = line[6:].replace(",", " ").split()
            continue
        tag = TAG.match(line)
        if not tag:
            out.append(f"L1 line with no [id]: {line[:60]}")
            continue
        ids.append(tag[1])
        if re.search(r";\s*was\b", line) and not (" until " in line and " because " in line):
            out.append(f"[{tag[1]}] keeps an old value without `until DATE because WHY`")
        if RELATIVE.search(line):
            out.append(f"a relative date (`{RELATIVE.search(line)[0]}`) in L1, which goes stale: {line[:60]}")
    out += [f"[{name}] is in L1 twice: one current value a fact" for name in sorted(set(ids)) if ids.count(name) > 1]
    names = sorted(set(ids) | set(sections))
    out += [f"[{a}] and [{b}] are one character apart" for n, a in enumerate(names) for b in names[n + 1:] if near(a, b)]
    if index is None:
        out.append("L1 does not end with `index:` naming the L2 sections")
    else:
        out += [f"index names [{name}] but L2 has no such section" for name in index if name not in sections]
        out += [f"L2 section [{name}] is not in L1's index" for name in sections if name not in index]
        out += [f"index names [{name}] {index.count(name)} times: each section once" for name in sorted(set(index)) if index.count(name) > 1]
    out += [f"L2 section [{name}] appears {order.count(name)} times: one section a place"
            for name in sorted(set(order)) if order.count(name) > 1]
    if book["stray"]:
        out.append(f"L2 has {len(book['stray'])} line(s) before its first [id] section: {book['stray'][0][:60]}")
    out += [f"@{name} points at no id" for name in sorted(set(re.findall(r"(?<![\w.])@([A-Za-z][\w-]*)", text)))
            if name not in set(ids) | set(sections)]
    for name, lines in sections.items():
        size = sum(1 for line in lines if not SECTION.match(line))
        if size > BIG:
            out.append(f"L2 section [{name}] is {size} lines: past 40 it gets its own file and a pointer")
    return out


def load(text: str) -> str:
    """L0 and L1, as written, and nothing of L2: what a session always carries."""
    kept, layer = [], None
    for line in text.replace("\r\n", "\n").split("\n"):
        found = LAYER.match(line)
        if found:
            layer = found[1]
        if layer in ("L0", "L1") and line.strip():
            kept.append(line.rstrip())
    return "\n".join(kept) + "\n"


def page(text: str, name: str) -> list[str] | None:
    """One L2 section, its [id] line first; None when the file has no such section."""
    return parse(text)["sections"].get(name)


def main(args: list[str]) -> int:
    if args[:1] == ["load"] and len(args) == 2:
        target = Path(args[1])
        if not target.is_file():
            print(f"REFUSED: not a file: {target}")
            return 2
        print(load(target.read_text(encoding="utf-8")), end="")
        print(f"(L2 is not loaded. One section: python .claude/hooks/indra_check.py page {target.as_posix()} <id>)")
        return 0
    if args[:1] == ["page"] and len(args) == 3:
        target, name = Path(args[1]), args[2].strip("[]")
        if not target.is_file():
            print(f"REFUSED: not a file: {target}")
            return 2
        lines = page(target.read_text(encoding="utf-8"), name)
        if lines is None:
            have = " ".join(parse(target.read_text(encoding="utf-8"))["order"]) or "none"
            print(f"not in memory: {target} has no L2 section [{name}]. It has: {have}")
            return 1
        print("\n".join(lines))
        return 0
    if not args:
        sys.exit("usage: indra_check.py [load | page] <memory file> [...]")
    bad = 0
    for arg in args:
        path = Path(arg)
        found = faults(path.read_text(encoding="utf-8")) if path.is_file() else ["no such file"]
        bad += len(found)
        for item in found:
            print(f"{path}: {item}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
