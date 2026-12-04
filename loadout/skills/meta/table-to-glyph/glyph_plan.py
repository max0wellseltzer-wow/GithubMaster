"""glyph_plan.py - plan a big table as a dense text block for an image, and prove the block loses nothing.

    python3 -B glyph_plan.py plan <table.md> [--cell 8x16] [--max-w 1568]   # writes the dense block to stdout, then the sizes
    python3 -B glyph_plan.py verify <table.md> <dense.txt>                  # every cell back, in order, or FAIL
    python3 -B glyph_plan.py --selftest

The dense block: line 1 `# columns: a | b | c`, then one line per table row, cells joined by ` | `. Nothing is
abbreviated; the verify step rebuilds every cell from the block. An image's token cost is estimated as
ceil(width/28) * ceil(height/28) + 3 (the rule in workshop/vaults/languages/sutra-glyph.md); --cell is the glyph box in
pixels, and --max-w caps the image width. Rendering the image is not done here (it needs an image library).
Standard library only. Reads only; writes to stdout.
"""
from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path


def cells(table: str) -> list[list[str]]:
    rows = []
    for line in table.splitlines():
        if line.startswith("|") and not set(line) <= set("|-: "):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def dense(rows: list[list[str]]) -> str:
    head, body = rows[0], rows[1:]
    return "\n".join(["# columns: " + " | ".join(head)] + [" | ".join(row) for row in body])


def size(block: str, cell: tuple[int, int], max_w: int) -> tuple[int, int, int]:
    per_line = max(1, max_w // cell[0])
    lines = sum(max(1, math.ceil(len(line) / per_line)) for line in block.splitlines())
    width, height = min(max_w, max(len(line) for line in block.splitlines()) * cell[0]), lines * cell[1]
    return width, height, math.ceil(width / 28) * math.ceil(height / 28) + 3


def verify(rows: list[list[str]], block: str) -> list[str]:
    lines = block.splitlines()
    if not lines or lines[0] != "# columns: " + " | ".join(rows[0]):
        return ["FAIL: the header line does not match the table's columns"]
    problems = []
    got = [line.split(" | ") for line in lines[1:]]
    if len(got) != len(rows) - 1:
        problems.append(f"FAIL: {len(got)} data lines, table has {len(rows) - 1} rows")
    for number, (want, have) in enumerate(zip(rows[1:], got), 1):
        if want != have:
            problems.append(f"FAIL: row {number} differs: {want} vs {have}")
    return problems or ["PASS: every cell back, in order"]


def selftest() -> int:
    table = "| name | value |\n|---|---|\n| a | 1 |\n| b | 2 |\n"
    rows = cells(table)
    block = dense(rows)
    problems = [] if verify(rows, block) == ["PASS: every cell back, in order"] else [f"good block failed: {verify(rows, block)}"]
    broken = block.replace("b | 2", "b | 3")
    problems += [] if any(line.startswith("FAIL") for line in verify(rows, broken)) else ["a changed cell passed"]
    width, height, tokens = size(block, (8, 16), 1568)
    problems += [] if tokens >= 4 else [f"token estimate too small: {tokens}"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("plan", "verify"):
        print(__doc__)
        return 0
    rows = cells(Path(argv[1]).read_text(encoding="utf-8"))
    if len(rows) < 2:
        print("REFUSED: the table has no data rows")
        return 1
    if argv[0] == "verify":
        out = verify(rows, Path(argv[2]).read_text(encoding="utf-8").rstrip("\n"))
        print("\n".join(out))
        return 1 if any(line.startswith("FAIL") for line in out) else 0
    cell = tuple(int(v) for v in argv[argv.index("--cell") + 1].split("x")) if "--cell" in argv else (8, 16)
    max_w = int(argv[argv.index("--max-w") + 1]) if "--max-w" in argv else 1568
    block = dense(rows)
    print(block)
    width, height, tokens = size(block, cell, max_w)
    print(f"# image {width}x{height} px, ~{tokens} tokens; table text ~{len(Path(argv[1]).read_bytes()) // 4} tokens",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
