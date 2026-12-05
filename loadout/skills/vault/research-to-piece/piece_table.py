"""piece_table.py - check a finding-to-piece table: every name in backticks must exist in this repo.

    python3 -B piece_table.py check <table.md>      # exit 1 when a name is MISSING; lists each row's names
    python3 -B piece_table.py --selftest

A row is a markdown table line. Each backticked span is checked by its first word:
  a word with a slash or a file ending (.py .md .json .txt .sh) must be a file under the repo, or a file of that
  name anywhere in it (a moved file is named, not lost);
  a word with a dot and no slash (a piece such as fractal.base) must be a folder under loadout/ with that name.
Other words (plain commands, labels) are not checked. Standard library only. Reads only.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

GHM = next(p for p in Path(__file__).resolve().parents if (p / "loadout" / "skillsGHM.py").is_file())
SPAN = re.compile(r"`([^`]+)`")
FILE_END = re.compile(r"\.(py|md|json|txt|sh)$")


def names(row: str) -> list[str]:
    return [span.split()[0] for span in SPAN.findall(row) if span.split()]


def exists(word: str, root: Path) -> bool:
    if "/" in word or FILE_END.search(word):
        return (root / word).is_file() or any(root.rglob(Path(word).name))
    if "." in word:
        return any(path.is_dir() and path.name == word for path in (root / "loadout").rglob("*"))
    return True


def check(text: str, root: Path = GHM) -> tuple[list[str], list[str]]:
    lines, missing = [], []
    for number, row in enumerate(text.splitlines(), 1):
        if not row.startswith("|") or set(row) <= set("|-: "):
            continue
        found = names(row)
        lines.append(f"line {number}: {', '.join(found) or '(no names)'}")
        missing += [f"MISSING line {number}: {word}" for word in found if not exists(word, root)]
    return lines, missing


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    (root / "loadout" / "kits" / "fractal.base").mkdir(parents=True)
    (root / "loadout" / "kits" / "fractal.base" / "fractal.py").write_text("x", encoding="utf-8")
    table = ("| finding | source | became |\n|---|---|---|\n"
             "| a | b | `fractal.base` and `fractal.py find` |\n"
             "| c | d | `loadout/kits/fractal.base/fractal.py` |\n"
             "| e | f | `gone.base` and `nothere.py` |\n")
    lines, missing = check(table, root)
    problems = [] if missing == ["MISSING line 5: gone.base", "MISSING line 5: nothere.py"] else [f"got {missing}"]
    want = ["line 1: (no names)", "line 3: fractal.base, fractal.py",
            "line 4: loadout/kits/fractal.base/fractal.py", "line 5: gone.base, nothere.py"]
    problems += [] if lines == want else [f"lines {lines}"]
    problems += [] if not any("line 2" in line for line in lines) else ["separator row was not skipped"]
    odd_lines, odd_missing = check("| a | `unclosed.py |\nnot a row `gone.py`\n|:--|--:|\n", root)
    problems += [] if odd_lines == ["line 1: (no names)"] and odd_missing == [] else [f"malformed {odd_lines} {odd_missing}"]
    problems += [] if check("", root) == ([], []) else ["empty table not empty"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) != 2 or argv[0] != "check":
        print(__doc__)
        return 0
    lines, missing = check(Path(argv[1]).read_text(encoding="utf-8"))
    print("\n".join(lines))
    print("\n".join(missing) or "names: all found")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
