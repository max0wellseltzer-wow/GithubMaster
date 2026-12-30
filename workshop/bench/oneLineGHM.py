"""oneLineGHM: can each piece be explained in one line? A piece that cannot is a split candidate. No session, no tokens.

Reads the "what it is" column of workshop/maps/PIECES.md (generated from each piece's own docstring/README) and flags:
  too long     over MAX chars, so it does not fit one line
  two sentences  a full stop followed by a capital: a second thing said after the first
  two jobs     " and ", " also ", "; " or ", then " joining two clauses, where the second clause starts with a verb
               (a word ending in s, or one of VERBS): `Writes X and refuses Y` is two jobs, `reads X and Y` is one
  empty        no description at all
Pieces whose kind folder is `starts`, `presets`, `stacks` are lists of other pieces, so only `empty` applies to them.

    python -B workshop/bench/oneLineGHM.py              every flagged piece, worst first, then a count per kind
    python -B workshop/bench/oneLineGHM.py <WORDS>      only pieces whose path holds WORDS
    python -B workshop/bench/oneLineGHM.py --selftest

Reads: workshop/maps/PIECES.md. Writes: nothing. Exit 1 when any piece is flagged.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX = 150
VERBS = {"refuse", "refuses", "install", "write", "writes", "read", "reads", "run", "runs", "check", "checks", "keep", "keeps",
         "stop", "stops", "block", "blocks", "warn", "warns", "tell", "tells", "show", "shows", "make", "makes", "add", "adds"}
JOIN = re.compile(r"\s+(?:and|also)\s+|;\s+|,\s+then\s+")
LISTS = ("starts", "presets", "stacks")


def piece_rows(text: str) -> list:
    """(path, description) for each row of PIECES.md's piece table."""
    rows = []
    for line in text.splitlines():
        m = re.match(r"\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|", line)
        if m and m.group(1) != "piece":
            rows.append((m.group(1), m.group(2)))
    return rows


def split_reason(desc: str):
    """Why a description is not one job, or ''."""
    if not desc:
        return "empty"
    if len(desc) > MAX:
        return f"too long ({len(desc)} chars)"
    if re.search(r"[a-z)`]\.\s+[A-Z]", desc):
        return "two sentences"
    for m in JOIN.finditer(desc):
        first = desc[m.end():].split(" ", 1)[0].lower().strip("`,.")
        if first in VERBS or (len(first) > 3 and first.endswith("s") and not first.endswith(("ss", "us", "is"))):
            return f"two jobs: ...{desc[max(0, m.start() - 20):m.end() + 20]}..."
    return ""


def flagged(rows: list, want: str = "") -> list:
    out = []
    for path, desc in rows:
        if want and want not in path:
            continue
        why = split_reason(desc)
        if why and (why == "empty" or path.split("/")[0] not in LISTS):
            out.append((path, why))
    return out


def selftest() -> int:
    text = ("| piece | what it is |\n|---|---|\n"
            "| `guards/a/a.base` | Refuse a push to main. |\n"
            "| `guards/b/b.base` | Refuse a push to main and writes a note to the ledger. |\n"
            "| `checks/c/c.base` | Reads the log and the config. |\n"
            "| `kits/d/d.base` | One thing. A second thing. |\n"
            f"| `kits/e/e.base` | {'x' * 160} |\n"
            "| `kits/f/f.base` |  |\n"
            "| `stacks/g/g.base` | Installs a and also installs b. |\n")
    got = dict(flagged(piece_rows(text)))
    assert "guards/a/a.base" not in got and "checks/c/c.base" not in got and "stacks/g/g.base" not in got, got
    assert got["guards/b/b.base"].startswith("two jobs"), got
    assert got["kits/d/d.base"] == "two sentences" and got["kits/e/e.base"].startswith("too long") and got["kits/f/f.base"] == "empty", got
    assert [p for p, _ in flagged(piece_rows(text), "kits/d")] == ["kits/d/d.base"]
    print("oneLineGHM selftest ok")
    return 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
    import mapGHM          # PIECES.md is generated, not committed: written first when missing
    rows = piece_rows(mapGHM.text(HERE.parents[1]))
    got = flagged(rows, " ".join(a for a in argv if not a.startswith("--")))
    for path, why in sorted(got, key=lambda g: g[1]):
        print(f"{path}: {why}")
    kinds = Counter(p.split("/")[0] for p, _ in got)
    print(f"{len(got)} of {len(rows)} pieces are split candidates: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
    return 1 if got else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
