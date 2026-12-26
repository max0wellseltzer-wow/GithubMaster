"""vows.py: what GithubMaster promised itself and never did, oldest first.

A piece's own page says "not measured yet", "not benched yet", "until it is proved". That is a promise with no date and nobody to
keep it. This finds each one, asks git when the line was written, and asks the bench whether it has been kept since:

    kept, unsaid     the bench has rows with this piece in the arm's name, so the sentence is no longer true: say the number
    owed             nothing yet; the days since the promise are the debt

    python -B vows.py                every promise, the kept ones first
    python -B vows.py --selftest

A row whose arm names the piece is a run, not yet a verdict (receiptsGHM gives that). A preset that holds the piece is not counted.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "workshop" / "bench"))
import rowsGHM  # noqa: E402

VOW = re.compile(r"\bnot (?:yet |been )*(?:measured|benched|proved|tried|tested|run)(?: on [\w' ]{3,30}?)? yet\b|\bnot yet (?:been )?(?:measured|benched|proved|tried|tested)\b|"
                 r"\bunmeasured (?:so far|yet)\b|\buntil (?:it|this|that) is (?:measured|benched|proved)\b", re.I)


def vows() -> list[tuple[str, int, str]]:
    """[(file, line, the sentence)] in the pieces' own pages; one promise a piece."""
    names = subprocess.run(["git", "-C", str(ROOT), "ls-files", "loadout/**/install.py", "loadout/stacks/*.txt"], capture_output=True, text=True).stdout.splitlines()
    out = []
    for name in names:
        page = (ROOT / name).read_text(encoding="utf-8", errors="replace").split("def selftest", 1)[0]
        got = VOW.search(re.sub(r"\n(?!\n)", " ", page))        # the page wraps its lines, so a promise may too
        if got:
            flat = re.sub(r"\n(?!\n)", " ", page)
            start = max(flat.rfind(". ", 0, got.start()) + 2, got.start() - 90)
            out.append((name, page[:got.start()].count("\n") + 1, flat[start:got.end() + 50].strip()))
    return out


def days(name: str, line: int, now: float) -> int:
    said = subprocess.run(["git", "-C", str(ROOT), "blame", "-p", f"-L{line},{line}", "--", name], capture_output=True, text=True).stdout
    when = re.search(r"^committer-time (\d+)", said, re.M)
    return int((now - int(when[1])) / 86400) if when else 0


def rows() -> Counter:
    """{a word of an arm's name: how many graded rows}: `lean-long~rtk.base` and `x+rtk.base` both count for rtk.base."""
    out = Counter()
    for line in rowsGHM.lines(ROOT / "workshop" / "bench" / "usage.txt", errors="replace"):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("verdict") in ("RIGHT", "WRONG"):
            out.update(set(re.split(r"[~+, ]", str(row.get("arm") or ""))))
    return out


def selftest() -> int:
    assert VOW.search("Not measured yet: a bench row") and VOW.search("Not yet measured on the bench") and not VOW.search("measured on 2026-12-01")
    assert VOW.search("not run on this machine yet") and not VOW.search("the file is not yet there")
    assert sum(rows().values()) > 100, "the bench's rows are not read"
    print("VOWS OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    ran, now, found = rows(), time.time(), []
    for name, line, said in vows():
        piece = Path(name).parent.name if name.endswith(".py") else Path(name).stem
        found.append((ran[piece], days(name, line, now), piece, f"{name}:{line}", said))
    kept = [f for f in found if f[0]]
    print(f"{len(found)} promises; {len(kept)} kept and still called unkept; oldest debt {max((f[1] for f in found if not f[0]), default=0)} days")
    for count, age, piece, where, said in sorted(found, key=lambda f: (-f[0], -f[1])):
        print(f"{'kept, unsaid' if count else 'owed':13} {age:3} days  {str(count) + ' rows' if count else '':10} {piece:22} {said[:170]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
