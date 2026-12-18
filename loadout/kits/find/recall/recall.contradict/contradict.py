"""Finds a key that two notes give two different numbers for, with where each value is and its last commit date.

    python -S -B contradict.py [repo]     one line a key: its values and where each one is; nothing when none
    python -S -B contradict.py --selftest proves it on a temp folder; exit 0 means it works

Card 210 (recall.contradict), bred from memory.errors (the wrong numbers that were written) x memory.changelog (the
dated history of an edit): a note pair that disagrees is found by reading lines, not by eye. A value line is
`key: number` or `key = number` at the start of a line (after an optional list dash). The key is lower-cased; a key
with two different numbers in two places is printed. The date is the last git commit touching that file ("?" when
there is no git). A heuristic: `Step: 2` in one note and `step: 3` in a recipe is a false alarm, and it is shown
so the owner decides. Read only. Cost every session: 0 at start; it runs when someone runs it. Measured: not measured.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

VALUE = re.compile(r"^\s*[-*]?\s*([A-Za-z][\w .\-/]{0,40}?)\s*(?::|=)\s*(-?\d+(?:\.\d+)?)\b")
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def contra_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts))


def contra_date(root: Path, rel: str) -> str:
    try:
        done = subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel], cwd=root, capture_output=True,
                              text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return "?"
    return done.stdout.strip() or "?"


def contra_keys(root: Path) -> dict[str, dict[str, list[str]]]:
    """key -> {number: ["note:line", ...]} for each key with two or more different numbers."""
    seen: dict[str, dict[str, list[str]]] = {}
    for note in contra_files(root):
        rel = note.relative_to(root).as_posix()
        for number, line in enumerate(note.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            hit = VALUE.match(line)
            if hit:
                seen.setdefault(hit.group(1).strip().lower(), {}).setdefault(hit.group(2), []).append(f"{rel}:{number}")
    return {key: found for key, found in seen.items() if len(found) > 1}


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    (root / "a.md").write_text("# a\nbudget: 500\n", encoding="utf-8")
    (root / "b.md").write_text("- Budget = 800\nbudget: 500\n", encoding="utf-8")
    (root / "c.md").write_text("2026-01-01|row|x|1>2|why\nplain text\n", encoding="utf-8")
    found = contra_keys(root)
    bad = ["the budget conflict was not found"] * ("budget" not in found)
    bad += ["the two budget values are not both shown"] * (sorted(found.get("budget", {})) != ["500", "800"])
    bad += ["a dated row or plain line was read as a key"] * (len(found) != 1)
    (root / "b.md").write_text("- Budget = 500\n", encoding="utf-8")
    bad += ["an agreeing pair was reported"] * bool(contra_keys(root))
    bad += ["an empty folder reported something"] * bool(contra_keys(Path(tempfile.mkdtemp())))
    for item in bad:
        print("  " + item)
    print("recall.contradict FAILED" if bad else "recall.contradict OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    for key, found in sorted(contra_keys(root).items()):
        said = "  vs  ".join(f"{number} at {', '.join(where)} [{contra_date(root, where[0].rsplit(':', 1)[0])}]"
                             for number, where in found.items())
        print(f"{key}: {said}")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv))
