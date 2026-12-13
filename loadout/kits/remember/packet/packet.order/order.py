"""packet.order: the files a handoff names, ranked by how often it refers to each per byte: read the first one first.

    python -S -B .claude/hooks/order.py HANDOFF.md [REPO]   prints the named files in reading order
    python order.py --selftest

A named file is a backticked path that exists under REPO (default: the current folder). Its score is the number of
times the handoff names it, divided by its size in KB (at least 0.1 KB). Ties sort by path. Nothing is printed when
the handoff names no existing file.
Card 253. Bred from packet.brief x handoff-loadout-size (heterosis): the brief lists, the size piece weighs, the child
orders by need per byte. Why: the cheap file a session needs most is read first. Cost every session: 0 at start; one
script run. Floor: the same file set, only reordered (exact). Dies if: sessions already read in an order that costs no
more tokens. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

NAMED = re.compile(r"`([\w./-]+\.\w+)`")


def reading_order(handoff: str, base: Path) -> list:
    counts = Counter(name for name in NAMED.findall(handoff) if (base / name).is_file())
    per_kb = {name: n / max((base / name).stat().st_size / 1024, 0.1) for name, n in counts.items()}
    return sorted(per_kb, key=lambda name: (-per_kb[name], name))


def selftest() -> int:
    import tempfile
    base, bad = Path(tempfile.mkdtemp()), []
    (base / "big.md").write_text("x" * 10240, encoding="utf-8")
    (base / "small.md").write_text("y" * 1024, encoding="utf-8")
    handoff = "see `big.md`, `big.md`, `big.md` and `small.md`; `missing.md` `missing.md`"
    order = reading_order(handoff, base)
    bad += ["the small file, named once per KB, was not read first"] * (order[:1] != ["small.md"])
    bad += ["the file set changed: a file was added or dropped"] * (sorted(order) != ["big.md", "small.md"])
    bad += ["a file that does not exist was ranked"] * ("missing.md" in order)
    bad += ["a handoff with no named file printed something"] * (reading_order("no names here", base) != [])
    for item in bad:
        print("  " + item)
    print("packet.order FAILED" if bad else "packet.order OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: order.py HANDOFF.md [REPO] | --selftest")
    base = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd()
    for name in reading_order(Path(sys.argv[1]).read_text(encoding="utf-8"), base):
        print(name)
