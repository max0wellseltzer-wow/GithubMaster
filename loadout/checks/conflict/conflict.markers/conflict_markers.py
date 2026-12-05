"""Check: no git-tracked text file holds a merge-conflict marker. Exit 1 names each file:line.

    python -S -B .claude/hooks/conflict_markers.py [folder]      run from the repo root by the gate
    python conflict_markers.py --selftest

A marker is the three-line shape at the start of a line: a line of seven "<", a line of seven "=" alone, a
line of seven ">" later on. A line that merely looks like one (a heading underline, a lone "=======") is not
flagged. Binary files (a NUL in the first 8 KB) are skipped. The file:line named is the opening line.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

OPEN, MID, CLOSE = "<" * 7, "=" * 7, ">" * 7


def markers(text: str) -> list:
    """Line numbers where a complete open/mid/close conflict starts."""
    found, start, seen = [], 0, False
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith(OPEN + " ") or line == OPEN:
            start, seen = n, False
        elif start and line == MID:
            seen = True
        elif start and seen and (line.startswith(CLOSE + " ") or line == CLOSE):
            found.append(start)
            start = 0
    return found


def main(argv: list) -> int:
    top, hits = Path(argv[0] if argv else ".").resolve(), []
    for name in kit.git(top, "ls-files", "-z").split("\0"):
        try:
            data = (top / name).read_bytes() if name else b""
        except OSError:
            continue
        if data and b"\0" not in data[:8000]:
            hits += [f"{name}:{n}" for n in markers(data.decode("utf-8", "replace"))]
    if hits:
        print("conflict.markers: merge-conflict markers left in: " + ", ".join(hits[:20]) + " ... resolve them, then save.")
    return 1 if hits else 0


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    bad += ["clean repo flagged"] * (main([str(top)]) != 0)
    conflict = f"a\n{OPEN} HEAD\nx\n{MID}\ny\n{CLOSE} other\nb\n"
    (top / "c.txt").write_text(conflict, encoding="utf-8")
    (top / "lone.txt").write_text(f"title\n{MID}\nbody\n", encoding="utf-8")
    (top / "bin.dat").write_bytes(b"\0" + conflict.encode())
    (top / "ind.txt").write_text("  " + OPEN + " x\n" + MID + "\n" + CLOSE + "\n", encoding="utf-8")
    kit.git(top, "add", ".")
    bad += ["missed the marker"] * (markers(conflict) != [2])
    bad += ["flagged a lone ======="] * bool(markers(f"t\n{MID}\nb\n"))
    bad += ["flagged an indented marker"] * bool(markers("  " + OPEN + " x\n" + MID + "\n" + CLOSE + "\n"))
    bad += ["tracked conflict passed"] * (main([str(top)]) != 1)
    kit.git(top, "rm", "-q", "--cached", "c.txt")
    bad += ["binary or lone line flagged"] * (main([str(top)]) != 0)
    return kit.report("CONFLICT.MARKERS", bad)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
