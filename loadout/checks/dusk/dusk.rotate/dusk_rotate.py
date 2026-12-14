"""dusk.rotate: at session end, keeps the newest 20 files and 200 KB in each scratch folder, and deletes the rest.

    SessionEnd hook:  python -S -B .claude/hooks/dusk_rotate.py --hook     rotates <git folder>/nap and <git folder>/dusk
    python dusk_rotate.py --selftest

Card 276, bred from sleep.fold x bigwrite.cap (heterosis: fold shrinks memory, the cap bounds one write, the child
bounds the whole folder). Files are ranked newest first by mtime; the newest file is never deleted, even when it is
over 200 KB; after it, files are kept while both limits hold. Each run appends one line to <git folder>/dusk/rotate.log:
"<time> <folder> kept=N deleted=M bytes=B". The folders live in the git folder, never tracked. Silent to the session.
Cost every session: 0 bytes at start; one hook run at session end that stats a few dozen files.
Measured: not measured.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MAX_FILES, MAX_BYTES = 20, 200_000
FOLDERS = ("nap", "dusk")


def plan(files: list) -> list:
    """Names to delete, from (name, size, mtime) rows. The newest row is always kept."""
    ranked = sorted(files, key=lambda row: row[2], reverse=True)
    keep_count, keep_bytes, drop = 0, 0, []
    for n, (name, size, _) in enumerate(ranked):
        if n == 0 or (keep_count < MAX_FILES and keep_bytes + size <= MAX_BYTES):
            keep_count, keep_bytes = keep_count + 1, keep_bytes + size
        else:
            drop.append(name)
    return drop


def rotate(folder: Path) -> tuple:
    """(kept, deleted) for one folder; (0, 0) when it does not exist."""
    if not folder.is_dir():
        return 0, 0
    rows = [(p.name, p.stat().st_size, p.stat().st_mtime) for p in folder.iterdir() if p.is_file()]
    drop = plan(rows)
    for name in drop:
        (folder / name).unlink(missing_ok=True)
    return len(rows) - len(drop), len(drop)


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionEnd":
        return None
    top = kit.root(ev)
    lines = []
    for name in FOLDERS:
        folder = kit.home(top) / name
        kept, deleted = rotate(folder)
        size = sum(p.stat().st_size for p in folder.iterdir() if p.is_file()) if folder.is_dir() else 0
        lines.append(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {name} kept={kept} deleted={deleted} bytes={size}")
    log = kit.home(top) / "dusk" / "rotate.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")
    return None


def selftest() -> int:
    import tempfile
    bad, now = [], time.time()
    many = [(f"f{n:02d}", 10, now - n) for n in range(25)]
    drop = plan(many)
    bad += [f"deleted {len(drop)}, not 5"] * (len(drop) != 5)
    bad += ["an old file was kept"] * (sorted(drop) != ["f20", "f21", "f22", "f23", "f24"])
    big = [("huge", 300_000, now), ("small", 10, now - 5), ("older", 10, now - 9)]
    bad += ["the newest file was deleted"] * ("huge" in plan(big))
    bad += ["files after an oversize newest were kept"] * (sorted(plan(big)) != ["older", "small"])
    folder = Path(tempfile.mkdtemp())
    for n in range(3):
        (folder / f"s{n}").write_text("x", encoding="utf-8")
    kept, deleted = rotate(folder)
    bad += [f"a folder under the limits lost files ({deleted})"] * (deleted != 0 or kept != 3)
    return kit.report("dusk.rotate", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
