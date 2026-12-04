"""Lists the notes that name a file path which is no longer in the repo.

    python -S -B pathcheck.py [repo]      one line a dead path: note:line and the path; nothing when none
    python -S -B pathcheck.py --selftest  proves it on a temp folder; exit 0 means it works

Card 216 (recall.pathcheck), bred from memory.graph (which note names which thing) x recall.edges (the links a note
holds): a path in a note that no longer exists is a dead link that no one sees. A path-like word is one with a
slash (`loadout/x/y.py`) or a file name with a known extension (`install.py`); a URL is skipped. Each word is tested
with os.path.exists from the repo root, so a bare file name is only found if it sits at the root. Read only.
Cost every session: 0 at start; it runs when someone runs it. Measured: not measured.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path

PATH = re.compile(r"(?<![\w:/.])((?:[\w.-]+/)+[\w.-]+|[\w-]+\.(?:py|md|json|sh|txt|toml|ya?ml))(?![\w/])")
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def dead_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts))


def dead_paths(root: Path) -> list[tuple[str, int, str]]:
    """(note, line, path) for each path-like word whose file is not there."""
    out = []
    for note in dead_files(root):
        rel = note.relative_to(root).as_posix()
        for number, line in enumerate(note.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for word in PATH.findall(line):
                if not os.path.exists(os.path.join(root, word)):
                    out.append((rel, number, word))
    return out


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    (root / "src").mkdir()
    (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "a.md").write_text("see src/app.py and docs/gone.md\nsee https://example.com/x/y.md\n", encoding="utf-8")
    (root / "b.md").write_text("runs install.py at the root\n", encoding="utf-8")
    found = dead_paths(root)
    bad = ["the missing docs/gone.md was not listed as a dead path"] * (("a.md", 1, "docs/gone.md") not in found)
    bad += ["a path that exists, or a URL, was listed"] * any(w in ("src/app.py", "example.com/x/y.md") for _, _, w in found)
    bad += ["a bare file name that is not at the root was not listed"] * (("b.md", 1, "install.py") not in found)
    (root / "install.py").write_text("", encoding="utf-8")
    (root / "a.md").write_text("see src/app.py only\n", encoding="utf-8")
    bad += ["a note with live paths reported something"] * bool(dead_paths(root))
    bad += ["an empty folder reported something"] * bool(dead_paths(Path(tempfile.mkdtemp())))
    for item in bad:
        print("  " + item)
    print("recall.pathcheck FAILED" if bad else "recall.pathcheck OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    for note, number, word in dead_paths(root):
        print(f"{note}:{number}  {word}")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv))
