"""index.stale: names the notes an index misses, and the index lines that point at nothing.

Card 181, bred from index.changed x index-staleness-sweep (crossover): changed says a file differs; this child names the
missing and the extra notes, so the fix is one line to read.

    python -B index_stale.py <index.md> <folder>     prints at most 10 lines: "missing: <name>" (listed, not there) and
                                               "unindexed: <name>" (a note the index does not list); nothing when clean
    python -B index_stale.py                         the SessionStart hook: audits ./index.md against its own folder
    python -B index_stale.py --selftest

Reads the index and a directory listing; writes nothing. Hidden folders are skipped. The hook is wired by install.py
with no matcher, so it runs at every session start and is silent when the index is clean. Cost every session: 0 at
start when clean; at most 10 lines when stale; one run per session. Measured: not measured.
"""

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

TOKEN = re.compile(r"[\w./-]+\.md\b")
MAX_LINES = 10


def notes(folder: Path, index: Path) -> list:
    found = []
    for dirpath, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        found += [os.path.relpath(Path(dirpath, f), folder).replace("\\", "/") for f in files
                  if f.endswith(".md") and Path(dirpath, f) != index]
    return sorted(found)


def audit(index: Path, folder: Path) -> list:
    try:
        text = index.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    listed, out = set(), []
    for token in TOKEN.findall(text):
        rel = os.path.normpath(token).replace("\\", "/")
        listed.add(rel)
        if not (folder / rel).is_file():
            out.append(f"missing: {rel}")
    out += [f"unindexed: {rel}" for rel in notes(folder, index) if rel not in listed]
    return out[:MAX_LINES]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    index = top / "index.md"
    if not index.is_file():
        return None
    lines = audit(index, index.parent)
    return kit.context("SessionStart", "[index.stale]\n" + "\n".join(lines)) if lines else None


def selftest() -> int:
    top = kit.sandbox()
    (top / "a.md").write_text("# a\n", encoding="utf-8")
    (top / "b.md").write_text("# b\n", encoding="utf-8")
    (top / "index.md").write_text("- a.md\n- gone.md\n", encoding="utf-8")
    bad = []
    got = audit(top / "index.md", top)
    bad += ["missing note not named"] * ("missing: gone.md" not in got)
    bad += ["unindexed note not named"] * ("unindexed: b.md" not in got)
    bad += ["a listed note was named unindexed"] * ("unindexed: a.md" in got)
    (top / "index.md").write_text("- a.md\n- b.md\n- README.md\n", encoding="utf-8")
    bad += ["a clean index was not silent"] * (audit(top / "index.md", top) != [])
    bad += ["the hook spoke on a clean index"] * (reply({"cwd": str(top)}) is not None)
    for n in range(15):
        (top / f"n{n:02d}.md").write_text("x\n", encoding="utf-8")
    bad += ["more than 10 lines were printed"] * (len(audit(top / "index.md", top)) != 10)
    return kit.report("INDEX STALE", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if len(a) == 2:
        print("\n".join(audit(Path(a[0]), Path(a[1]))))
    else:
        kit.run(reply)
