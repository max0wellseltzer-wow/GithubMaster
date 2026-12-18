"""sleep.index: a night job that rebuilds the trigram index (and the definition map, when installed) only when the files changed.

    python -S -B .claude/hooks/sleep_index.py [repo]       the job sleep.runner runs; prints one line
    python sleep_index.py --selftest

Change test (the card's "only for what card 024 says changed", built as size and mtime of every file git tracks, kept in
<git folder>/ghm-night/index.json): nothing changed and the index exists -> "fresh", nothing is rebuilt. Any change ->
trigram_index.build runs over the whole tree (the floor, "equal to a full rebuild, byte for byte", holds because it IS a
full rebuild); the definition map is rewritten to graphify-out/defs_map.txt when defs_map.py sits beside and a code file
changed. Core only: skip when fresh; no per-file patching of the index.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = [p for p in HERE.parents if p.name == "kits"][:1]
sys.path[:0] = [str(HERE)] + [str(k) for k in KITS] + [str(k / "find" / "index" / "index.trigram") for k in KITS]
import hookkit as kit  # noqa: E402

CODE = {".py", ".js", ".ts", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".sh"}
MAP = Path("graphify-out") / "defs_map.txt"


def stamps(top: Path) -> dict:
    """{tracked path: [size, mtime_ns]}"""
    out = {}
    for rel in filter(None, kit.git(top, "ls-files", "-z").split("\0")):
        try:
            st = (top / rel).stat()
            out[rel] = [st.st_size, st.st_mtime_ns]
        except OSError:
            pass
    return out


def night(top: Path, trigram) -> str:
    top, now = Path(top).resolve(), stamps(Path(top).resolve())
    before = kit.load(top, "ghm-night/index.json")
    changed = sorted(p for p in now if before.get(p) != now[p]) + sorted(p for p in before if p not in now)
    if not changed and (top / trigram.OUT).is_file():
        return "fresh"
    files, _ = trigram.build(top)
    note = ""
    try:
        import defs_map
        if any(Path(p).suffix in CODE for p in changed):
            (top / MAP).write_text(defs_map.build(top, 2000), encoding="utf-8")
            note = " + defs map"
    except ImportError:
        pass
    kit.save(top, "ghm-night/index.json", now)
    return f"rebuilt {files} files after {len(changed)} changes{note}"


def dump(top: Path) -> list:
    import sqlite3
    db = sqlite3.connect(Path(top) / "graphify-out" / "trigrams.sqlite")
    rows = db.execute("SELECT * FROM files").fetchall() + db.execute("SELECT * FROM tri ORDER BY t").fetchall()
    db.close()
    return rows


def selftest() -> int:
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # a throwaway repo takes no config of the machine
    import trigram_index
    top = kit.sandbox()
    (top / "a.txt").write_text("alpha beta gamma\n")
    subprocess.run(["git", "-C", str(top), "add", "."], capture_output=True)
    bad = []
    first = night(top, trigram_index)
    bad += [f"first run: {first}"] * (not first.startswith("rebuilt"))
    bad += ["not silent when fresh"] * (night(top, trigram_index) != "fresh")
    time.sleep(0.02)
    (top / "a.txt").write_text("alpha delta omega\n")
    again = night(top, trigram_index)
    bad += [f"edit missed: {again}"] * ("1 changes" not in again)
    mine = dump(top)
    trigram_index.build(top)
    bad += ["incremental differs from a full rebuild"] * (mine != dump(top))
    bad += ["edit not in index"] * (trigram_index.find(top, ["omega"]) != ["a.txt"])
    return kit.report("sleep.index", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    import trigram_index
    print("sleep.index:", night(Path(sys.argv[1] if len(sys.argv) > 1 else "."), trigram_index))
