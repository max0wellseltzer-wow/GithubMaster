"""Cost per prompt tag and the META share of the bill, from scratch/spend/turns.csv.

    python .claude/hooks/tags.py [turns.csv]      prints tokens and share per tag, then the META share
    python tags.py --selftest

turns.csv is written by spend.perturn: turn,tokens,tag,session (tag META, WORK or -); every session is counted. The bill is the sum of the csv's
tokens, so the shares sum to the bill (to 100% within rounding). Builds the core only: the bill is the csv's own
sum, not budget.bill's priced total. Why: card 122, bred from budget.bill x brain `turn-cost-by-tag`: META cost
(process work) shows as a share of the bill. Cost: 0 at start; one script run. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path


def shares(text: str) -> dict:
    tags: dict = {}
    for row in text.splitlines()[1:]:
        cells = row.split(",")
        if len(cells) >= 2 and cells[1].strip().isdigit():
            tag = cells[2].strip() if len(cells) > 2 and cells[2].strip() else "-"
            tags[tag] = tags.get(tag, 0) + int(cells[1])
    return tags


def render(tags: dict) -> str:
    bill = sum(tags.values())
    if not bill:
        return "no turns logged"
    lines = [f"{t:<6} {n:>9} tokens  {n * 1000 // bill / 10:5.1f}%" for t, n in sorted(tags.items(), key=lambda kv: -kv[1])]
    return "\n".join(lines + [f"bill   {bill:>9} tokens", f"META share {tags.get('META', 0) * 1000 // bill / 10:.1f}%"])


def selftest() -> int:
    import tempfile
    bad = []
    tags = shares("turn,tokens,tag\n1,600,WORK\n2,300,META\n3,100,-\n4,200,WORK\n")
    bad += [f"sums wrong: {tags}"] * (tags != {"WORK": 800, "META": 300, "-": 100})
    out = render(tags)
    bad += ["META share not 25.0%"] * ("META share 25.0%" not in out)
    bad += ["bill line wrong"] * ("1200 tokens" not in out.splitlines()[-2])
    bad += ["empty csv not silent-ish"] * (render(shares("turn,tokens,tag\n")) != "no turns logged")
    bad += ["a bad row counted"] * (shares("turn,tokens,tag\nx,abc,META\n") != {})
    f = Path(tempfile.mkdtemp()) / "turns.csv"
    f.write_text("turn,tokens,tag\n1,50,META\n", encoding="utf-8")
    bad += ["file read wrong"] * (shares(f.read_text(encoding="utf-8")) != {"META": 50})
    for item in bad:
        print("  " + item)
    print("spend.tags FAILED" if bad else "spend.tags OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        print(render(shares(Path(sys.argv[1] if len(sys.argv) > 1 else "scratch/spend/turns.csv").read_text(encoding="utf-8"))))
    except OSError as err:
        sys.exit(f"tags.py: {err}")
