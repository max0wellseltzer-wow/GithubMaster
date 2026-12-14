"""Lists notes that can never be reached: no other note links to them and index.md does not name them.

    python -S -B orphan.py [repo]         prints each orphan path; prints nothing when there are none
    python -S -B orphan.py --selftest     proves it on a temp folder; exit 0 means it works

Card 208 (recall.orphan), bred from memory.base (the notes) x recall.edges (who links to whom): joined, they find the
notes that no link reaches. A link is a markdown link `](name.md)` or a wikilink `[[name]]`, matched by file stem.
index.md at the repo root is the front door: a note it names is reachable, and index.md itself is never an orphan.
Read only; it parses every note once. Cost every session: 0 at start; it runs when someone runs it.
Measured: not measured.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}
LINK = re.compile(r"\]\(([^)\s#]+\.md)|\[\[([^\]|#]+)")


def orphan_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts))


def orphan_links(note: Path) -> set[str]:
    """The stems of the notes this one names, from its markdown links and wikilinks."""
    found: set[str] = set()
    for hit in LINK.finditer(note.read_text(encoding="utf-8", errors="replace")):
        target = hit.group(1) or hit.group(2)
        found.add(Path(target.strip()).stem)
    return found


def orphan_list(root: Path) -> list[str]:
    index = root / "index.md"
    notes = [p for p in orphan_files(root) if p != index]
    reached = orphan_links(index) if index.is_file() else set()
    for note in notes:
        reached |= orphan_links(note) - {note.stem}
    return [n.relative_to(root).as_posix() for n in notes if n.stem not in reached]


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    (root / "index.md").write_text("start at [[a]]\n", encoding="utf-8")
    (root / "a.md").write_text("then [[b]]\n", encoding="utf-8")
    (root / "b.md").write_text("no links here\n", encoding="utf-8")
    (root / "c.md").write_text("nobody points at me\n", encoding="utf-8")
    bad = ["the orphan was not listed, or another note was"] * (orphan_list(root) != ["c.md"])
    (root / "c.md").write_text("reached\n", encoding="utf-8")
    (root / "index.md").write_text("start at [[a]] and [[c]]\n", encoding="utf-8")
    bad += ["a note the index names was listed"] * bool(orphan_list(root))
    bad += ["an empty folder listed something"] * bool(orphan_list(Path(tempfile.mkdtemp())))
    for item in bad:
        print("  " + item)
    print("recall.orphan FAILED" if bad else "recall.orphan OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    for path in orphan_list(root):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv))
