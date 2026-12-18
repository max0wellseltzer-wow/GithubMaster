"""index.tombstone: Lists the lines of an index whose file no longer exists; with --apply, removes them.

    python -S -B .claude/hooks/index_tombstone.py <index.md>            one "N: line" for each dead line; exit 1 if any
    python -S -B .claude/hooks/index_tombstone.py <index.md> --apply    also rewrites the index without them; the removed
                                                                        lines are kept in the git folder (index.tombstones.json)
    python index_tombstone.py --selftest

A line names a file in backticks (`notes/a.md`) or as a markdown link target ([a](a.md)). That file is looked up beside
the index, then from the checkout's top folder. A line whose file is gone is dead. A line naming no file, a link to a web
address, and a line whose file is there are live. Live lines are written back byte for byte, line endings included.
Why: card 194 (index.cold x index-staleness-sweep, pollination): deleted notes leave a marker, so the index drops them
without a rebuild. Parents: index.cold (the index being swept) and index-staleness-sweep (the check that a file is gone).
Cost every session: 0 at start; the script runs only when a person runs it.
Quality floor (card 194): live lines are byte-identical after apply (held by the selftest). Kill test: a live line
removed in any of 20 trials.
Measured: not measured.
Builds the core only: the file test is existence; a moved file counts as gone, and the record is an audit list, not a redirect.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD = "index.tombstones.json"
NAMED = re.compile(r"`([^`\s]+\.[A-Za-z]\w*)`|\]\(([^)\s#]+)\)")


def tomb_named(line: str):
    found = NAMED.search(line)
    if not found:
        return None
    target = found.group(1) or found.group(2)
    return None if "://" in target else target


def tomb_dead(line: str, folder: Path, top: Path) -> bool:
    target = tomb_named(line)
    return target is not None and not ((folder / target).exists() or (top / target).exists())


def tomb_scan(index: Path, top: Path) -> tuple:
    """(all lines with their endings, [(number, line)] of the dead ones)."""
    with open(index, encoding="utf-8", newline="") as fh:
        lines = fh.readlines()
    return lines, [(n, line) for n, line in enumerate(lines, 1) if tomb_dead(line, index.parent, top)]


def tomb_remove(index: Path, top: Path, lines: list, dead: list) -> None:
    gone = {n for n, _ in dead}
    with open(index, "w", encoding="utf-8", newline="") as fh:
        fh.writelines(line for n, line in enumerate(lines, 1) if n not in gone)
    record = kit.load(top, RECORD, {})
    record.setdefault(index.relative_to(top).as_posix(), []).extend(line for _, line in dead)
    kit.save(top, RECORD, record)


def tomb_cli(argv: list) -> int:
    index = Path(argv[0]).resolve()
    if not index.is_file():
        print(f"index.tombstone: no such file: {argv[0]}")
        return 2
    top = kit.root({"cwd": str(index.parent)}).resolve()
    lines, dead = tomb_scan(index, top)
    for n, line in dead:
        print(f"{n}: {line.rstrip()}")
    if dead and "--apply" in argv:
        tomb_remove(index, top, lines, dead)
        print(f"index.tombstone: removed {len(dead)} line(s)")
    return 1 if dead else 0


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    (top / "notes").mkdir()
    (top / "notes" / "a.md").write_text("A\n", encoding="utf-8")
    index = top / "notes" / "index.md"
    original = ("# Index\r\n- [a](a.md)\r\n- `gone.py` the old script\r\n"
                "- [web](https://example.com/b.md)\r\nprose with no file\r\n")
    index.write_bytes(original.encode("utf-8"))
    lines, dead = tomb_scan(index, top)
    if [n for n, _ in dead] != [3]:
        bad.append(f"dead lines were {[n for n, _ in dead]}, want [3]")
    tomb_remove(index, top, lines, dead)
    want = "".join(line for line in original.splitlines(keepends=True) if "gone.py" not in line)
    if index.read_bytes().decode("utf-8") != want:
        bad.append("live lines were not kept byte for byte")
    if tomb_scan(index, top)[1]:
        bad.append("a clean index still lists dead lines")
    if len(kit.load(top, RECORD, {}).get("notes/index.md", [])) != 1:
        bad.append("the removed line was not kept in the record")
    return kit.report("index.tombstone", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(tomb_cli(sys.argv[1:]) if sys.argv[1:] else 2)
