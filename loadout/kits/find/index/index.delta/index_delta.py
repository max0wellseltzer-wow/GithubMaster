"""index.delta: Re-digests only the changed chunks of a file and prints the line ranges that changed.

    python -S -B .claude/hooks/index_delta.py <file>     one "lines A-B" a line per changed range; then stores the new digests
    python index_delta.py --selftest

A file is cut into chunks of 50 lines and each chunk's sha256 is kept in the git folder (index.chunks.json, never
tracked): {file: [digest, ...]}. A run re-reads the file, prints the range of each chunk whose digest differs or is
new, and stores the new digests. A file with no record prints one range covering all its lines. Lines removed from
the end print as one range at the new last line. Silent when nothing changed. Exit 2 when the file is missing.
Why: card 188 (index.changed x index.chunks, symbiogenesis): re-digest only the changed chunks of a changed file,
where index.changed re-reads the whole file. Parents: index.changed (card 023) and index.chunks (card 024).
Cost every session: nothing at start; disk only, one 64-character digest per 50 lines of each file.
Quality floor (card 188): a changed file always shows at least its changed range. Kill test: a one-line edit in a
2,000-line file prints over 100 lines of range.
Limit: the chunks are fixed, so an insertion moves every later line into a new chunk and the range runs to the end.
Measured: not measured.
Builds the core only: the chunking and the range print. It does not decide which files changed (index.changed does).
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD, SIZE = "index.chunks.json", 50


def delta_digests(lines: list) -> list:
    return [hashlib.sha256("\n".join(lines[i:i + SIZE]).encode("utf-8")).hexdigest()
            for i in range(0, len(lines), SIZE)]


def delta_ranges(old: list, new: list, count: int) -> list:
    """(first, last) line numbers of the chunks whose digest differs from the record, adjacent chunks joined."""
    changed = [i for i in range(len(new)) if i >= len(old) or old[i] != new[i]]
    ranges = []
    for i in changed:
        first, last = i * SIZE + 1, min((i + 1) * SIZE, count)
        if ranges and ranges[-1][1] + 1 == first:
            ranges[-1] = (ranges[-1][0], last)
        else:
            ranges.append((first, last))
    if len(old) > len(new):
        ranges.append((max(count, 1), max(count, 1)))
    return ranges


def delta_run(top: Path, path: Path) -> list:
    rel = path.relative_to(top).as_posix()
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    new = delta_digests(lines)
    record = kit.load(top, RECORD)
    old = record.get(rel)
    if old is None:
        ranges = [(1, len(lines))] if lines else []
    else:
        ranges = delta_ranges(old, new, len(lines))
    record[rel] = new
    kit.save(top, RECORD, record)
    return ranges


def delta_cli(argv: list) -> int:
    path = Path(argv[0]).resolve()
    if not path.is_file():
        print(f"index.delta: no such file: {argv[0]}")
        return 2
    top = kit.root({"cwd": str(path.parent)}).resolve()
    for first, last in delta_run(top, path):
        print(f"lines {first}-{last}")
    return 0


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    path = top / "big.txt"
    path.write_text("".join(f"row {n}\n" for n in range(1, 2001)), encoding="utf-8")
    if delta_run(top, path) != [(1, 2000)]:
        bad.append("the first digest did not name the whole file")
    if delta_run(top, path) != []:
        bad.append("an unchanged file named a range")
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[1199] = "changed"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    got = delta_run(top, path)
    if len(got) != 1 or not got[0][0] <= 1200 <= got[0][1] or got[0][1] - got[0][0] + 1 > 100:
        bad.append(f"a one-line edit gave {got}, not one range of 100 lines or less around line 1200")
    path.write_text("\n".join(lines[:1000]) + "\n", encoding="utf-8")
    if not delta_run(top, path):
        bad.append("a file cut short named no range")
    return kit.report("index.delta", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(delta_cli(sys.argv[1:2] or [""]))
