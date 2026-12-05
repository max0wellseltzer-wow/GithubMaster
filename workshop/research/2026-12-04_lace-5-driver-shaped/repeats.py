"""repeats - do the model's one-off analysis scripts (python -c / heredoc) come back? Clusters them by token overlap.

    python -I -B repeats.py <transcript-or-folder>... [--min 0.5]

Each Bash call that runs inline Python (a compute call in shape.py) is cut to its Python text, with paths, numbers and
string literals replaced by placeholders, then split into word 4-grams. Two scripts are "the same analysis" when their
4-gram sets overlap by at least --min (Jaccard). Prints the clusters with more than one member, largest first.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shape  # noqa: E402


def scripts(path: Path) -> list[str]:
    out = []
    for c in shape.roundtrips.load(path):
        for t in c["tools"]:
            cmd = str((t.get("input") or {}).get("command") or "") if t.get("name") == "Bash" else ""
            if re.search(r"\bpython3?\s+(-\w+\s+)*(-c\b|-\s*<<|<<)", cmd):
                out.append(cmd)
    return out


def norm(s: str) -> set[tuple]:
    s = re.sub(r"(['\"]).*?\1", " S ", s)
    s = re.sub(r"[/~][\w./-]+", " P ", s)
    s = re.sub(r"\d+", " N ", s)
    w = re.findall(r"[A-Za-z_]+|[^\sA-Za-z_]", s)
    return {tuple(w[i:i + 4]) for i in range(len(w) - 3)}


def main(argv: list[str]) -> int:
    paths = [a for a in argv if not a.startswith("--") and not re.fullmatch(r"[\d.]+", a)]
    if not paths:
        print(__doc__)
        return 2
    lim = float(argv[argv.index("--min") + 1]) if "--min" in argv else 0.5
    items = [(f, s, norm(s)) for f in shape.roundtrips.files(paths) for s in scripts(f)]
    items = [x for x in items if len(x[2]) >= 8]
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][2], items[j][2]
            if len(a & b) / len(a | b) >= lim:
                parent[find(i)] = find(j)
    groups: dict[int, list[int]] = {}
    for i in range(len(items)):
        groups.setdefault(find(i), []).append(i)
    multi = sorted((g for g in groups.values() if len(g) > 1), key=len, reverse=True)
    files_per = [len({items[i][0] for i in g}) for g in multi]
    print(f"{len(items)} inline scripts; {sum(map(len, multi))} in {len(multi)} repeat clusters "
          f"({sum(1 for n in files_per if n > 1)} clusters span more than one transcript)")
    for g, nf in zip(multi[:12], files_per):
        first = re.sub(r"\s+", " ", items[g[0]][1])[:150]
        print(f"- x{len(g)} in {nf} transcripts: {first}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
