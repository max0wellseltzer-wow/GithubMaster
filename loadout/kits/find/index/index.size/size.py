"""index.size: which folders are big and never read? The biggest 10 by bytes, with days since each was last read.

    python .claude/hooks/size.py <root>          10 folders: "<bytes> <files> <days since read> <folder>", biggest first
    python -B size.py --selftest

Card 199, bred from index.count x index.cold (mediant: per-folder bytes and counts, so cold folders show first).
Why: a big folder nobody opens is the first thing to move or cut; `du` gives the size, not whether anything reads it.
Each direct folder of <root> is counted with everything under it; files directly in <root> count as ".". "Last read"
is the newest access time (atime) of any file in the folder, so a filesystem that never updates atime shows every
folder as old: that is the one way the number can lie. Prints nothing for an empty root. Cost every session: 0 at
start; one walk on demand. Measured: not measured (the floor, totals within 1% of du, is checked by selftest only
on a sample). Standard library only.
"""

import os
import sys
import time
from pathlib import Path

TOP = 10


def folders(root: Path) -> list:
    """[(bytes, files, days since read, name)] for each direct folder and for '.', biggest first."""
    rows, now = [], time.time()
    for name in ["."] + sorted(p.name for p in root.iterdir() if p.is_dir()):
        size, files, newest = 0, 0, 0.0
        walked = [(root, [], [p.name for p in root.iterdir() if p.is_file()])] if name == "." else os.walk(root / name)
        for dirpath, _dirs, filenames in walked:
            for file in filenames:
                stat = (Path(dirpath) / file).stat()
                size, files, newest = size + stat.st_size, files + 1, max(newest, stat.st_atime)
        if files:
            days = (now - newest) / 86400 if newest else float("inf")
            rows.append((size, files, days, name))
    return sorted(rows, key=lambda row: (-row[0], row[3]))[:TOP]


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "big" / "deep").mkdir(parents=True)
        (root / "big" / "one.txt").write_bytes(b"x" * 3000)
        (root / "big" / "deep" / "two.txt").write_bytes(b"y" * 2000)
        (root / "small").mkdir()
        (root / "small" / "s.txt").write_bytes(b"z" * 10)
        (root / "top.txt").write_bytes(b"t" * 5)
        got = folders(root)
        byname = {row[3]: row for row in got}
        bad += [f"big folder is {got[0][3] if got else None}, not big"] * (not got or got[0][3] != "big")
        bad += [f"big bytes {byname.get('big', (0,))[0]}, not 5000"] * (byname.get("big", (0,))[0] != 5000)
        bad += [f"total {sum(r[0] for r in got)} is not 5015"] * (sum(r[0] for r in got) != 5015)
        bad += ["a fresh file reads as never read"] * (byname.get("big", (0, 0, 1e9))[2] > 1)
        empty = Path(tempfile.mkdtemp())
        bad += [f"an empty root listed {folders(empty)}"] * bool(folders(empty))
    for item in bad:
        print("  " + item)
    print("index.size FAILED" if bad else "index.size OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        raise SystemExit("usage: size.py <root>")
    for size, files, days, name in folders(Path(sys.argv[1])):
        print(f"{size} {files} {days:.0f} {name}" if days != float("inf") else f"{size} {files} never {name}")
