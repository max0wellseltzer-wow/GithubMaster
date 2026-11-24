"""Is this memory file in indra form? Exit 0 when it is; else one line a fault and exit 1.

    python indra_check.py <memory file> [<memory file> ...]

Checked, from the indra page of Max's languages: L0 is one line; every L1 line carries an [id] and no id is used
twice (one current value a fact); a line that keeps an old value says `was ... until DATE because WHY`; L1 ends
with `index:` naming the L2 sections; every name there has a section and every section is named; every @id
points at an id that exists; no L2 section runs past 40 lines without a file of its own. Standard library only.
"""

import re
import sys
from pathlib import Path

LAYER = re.compile(r"^#{0,3}\s*(L[0-3])\b")
TAG = re.compile(r"^\[([^\]\s]+)\]")


def faults(text: str) -> list[str]:
    layers: dict[str, list[str]] = {}
    here = None
    for line in text.splitlines():
        found = LAYER.match(line)
        if found:
            here = found[1]
            rest = line[found.end():].split(":", 1)[1].strip() if ":" in line[found.end():] else ""
            layers[here] = [rest] if rest else []        # `L0 bindu: the one line` on the layer's own line
        elif here and line.strip():
            layers[here].append(line.rstrip())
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
    out += [f"[{name}] is in L1 twice: one current value a fact" for name in sorted(set(ids)) if ids.count(name) > 1]
    sections: dict[str, int] = {}
    now = None
    for line in layers["L2"]:
        head = re.match(r"^#{0,4}\s*\[([^\]\s]+)\]", line)
        if head:
            now = head[1]
            sections[now] = 0
        elif now:
            sections[now] += 1
    if index is None:
        out.append("L1 does not end with `index:` naming the L2 sections")
    else:
        out += [f"index names [{name}] but L2 has no such section" for name in index if name not in sections]
        out += [f"L2 section [{name}] is not in L1's index" for name in sections if name not in index]
    known = set(ids) | set(sections)
    out += [f"@{name} points at no id" for name in sorted(set(re.findall(r"(?<![\w.])@([A-Za-z][\w-]*)", text))) if name not in known]
    out += [f"L2 section [{name}] is {size} lines: past 40 it gets its own file and a pointer"
            for name, size in sections.items() if size > 40]
    return out


if __name__ == "__main__":
    paths = [Path(arg) for arg in sys.argv[1:]]
    if not paths:
        sys.exit("usage: indra_check.py <memory file> [...]")
    bad = 0
    for path in paths:
        found = faults(path.read_text(encoding="utf-8")) if path.is_file() else ["no such file"]
        bad += len(found)
        for item in found:
            print(f"{path}: {item}")
    sys.exit(1 if bad else 0)
