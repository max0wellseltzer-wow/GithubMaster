"""name_distance.py - names one character apart: a memory file's ids, or a code file's definitions.

    python name_distance.py memory <memory file> [...]   the [id] names of an indra memory file
    python name_distance.py code <source file> [...]     def, class and top-level assignment names
    python name_distance.py --selftest

Exit 0 when no pair is one character apart; exit 1 and one line a pair when some are. Reads only. The one-character
test is indra_check.near (memory.indra), the same rule the indra gate uses. Two names one character apart are read
alike by a model and by a person skimming; the pair is what gets renamed. Standard library only.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

GHM = next(p for p in Path(__file__).resolve().parents if (p / "loadout" / "skillsGHM.py").is_file())
sys.path.insert(0, str(GHM / "loadout" / "kits" / "remember" / "memory" / "memory.indra"))
import indra_check  # noqa: E402  (near: one character changed, added or left out)

DEFINED = re.compile(r"^(?:def|class)\s+([A-Za-z_]\w*)|^([A-Za-z_]\w*)\s*=(?!=)", re.M)


def names_of(path: Path, mode: str) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if mode == "memory":
        book = indra_check.parse(text)
        tags, header = set(), True
        for line in book["layers"].get("L1", []):
            if tag := indra_check.TAG.match(line):          # standard form: [id] lines
                tags.add(tag[1])
            elif "|" in line and header:                    # codebook form: the table header row is skipped
                header = False
            elif "|" in line:
                tags.add(line.split("|")[0].strip())
        return sorted(tags | set(book["sections"]))
    return sorted({a or b for a, b in DEFINED.findall(text)})


def pairs(found: dict[str, list[str]]) -> list[str]:
    """Every pair of names one character apart, with the file or files each name came from."""
    where: dict[str, list[str]] = {}
    for path, names in found.items():
        for name in names:
            where.setdefault(name, []).append(path)
    keys = sorted(where)
    return [f"{a} ({', '.join(where[a])}) and {b} ({', '.join(where[b])}) are one character apart"
            for i, a in enumerate(keys) for b in keys[i + 1:] if indra_check.near(a, b)]


def selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        memory = Path(tmp) / "mem.md"
        memory.write_text("# L0 bindu: test\n## L1 sutra\n[cost] 4.10\n[costs] 5.20\n[hook] on\n## L2 bhashya\n[cost] 1\n", encoding="utf-8")
        if not pairs({str(memory): names_of(memory, "memory")}):
            problems.append("cost and costs in a memory file were not caught")
        table = Path(tmp) / "table.md"
        table.write_text("## L0 bindu\nx\n## L1 sutra\nitem|value\ncost|4.10\ncosts|5.20\nhook|on\n## L2 bhashya\n", encoding="utf-8")
        if not pairs({str(table): names_of(table, "memory")}):
            problems.append("cost and costs in a codebook table were not caught")
        code = Path(tmp) / "mod.py"
        code.write_text("def load_row(x):\n    return x\n\ndef load_rows(x):\n    return x\n\nLIMIT = 3\n",
                        encoding="utf-8")
        got = pairs({str(code): names_of(code, "code")})
        if len(got) != 1 or "load_row" not in got[0]:
            problems.append("load_row and load_rows in code were not caught, or something else was")
        other = Path(tmp) / "other.py"
        other.write_text("def read(x):\n    return x\n", encoding="utf-8")
        if pairs({str(code): ["LIMIT"], str(other): names_of(other, "code")}):
            problems.append("unlike names were flagged")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("NAME DISTANCE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("memory", "code"):
        print(__doc__.split("\n\n")[1])
        return 2
    found = {str(Path(arg)): names_of(Path(arg), argv[0]) for arg in argv[1:]}
    hits = pairs(found)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for hit in hits[:50]:
        print(hit)
    print(f"{len(hits)} pair(s) one character apart" + (" (first 50 shown)" if len(hits) > 50 else ""))
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
