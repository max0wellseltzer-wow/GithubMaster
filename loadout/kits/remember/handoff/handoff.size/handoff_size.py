"""handoff.size: sums the bytes of the files a handoff names, and lists the largest to drop until under a cap.

    python -S -B .claude/hooks/handoff_size.py HANDOFF.md [--cap 6000]
    python handoff_size.py --selftest

Card 242, bred from `handoff-loadout-size` x `packet.brief` (mediant: the first measures the load a handoff asks for;
the second caps the brief; the child cuts the named files to the cap). The named files are the paths in the handoff
that end in a known extension and exist under the handoff's folder. It prints the total bytes of those files, then the
files to drop, largest first, until what is left is under --cap, and exits 1 when the total is over the cap. Floor
(card): the byte sum equals `wc -c` of the files, exactly. Dies if handoffs in this repo already load under the cap.
Cost every session: 0 at start; one script run when a person runs it.
Measured: not measured. Standard library only; it is a plain script, placed by install.py.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

DEFAULT_CAP = 6000
NAMED = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.(?:py|md|json|jsonl|txt|toml|yml|yaml|sh|js|ts|fzm|cfg|ini))(?![\w/-])")


def sized_files(handoff: Path) -> dict[str, int]:
    root = handoff.resolve().parent
    names = sorted(set(NAMED.findall(handoff.read_text(encoding="utf-8", errors="replace"))))
    return {name: (root / name).stat().st_size for name in names if (root / name).is_file()}


def drop_order(sizes: dict[str, int], cap: int) -> tuple[int, list[str]]:
    total, left, dropped = sum(sizes.values()), sum(sizes.values()), []
    for name, size in sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0])):
        if left <= cap:
            break
        dropped.append(name)
        left -= size
    return total, dropped


def main(argv: list[str]) -> int:
    if argv[1:2] == ["--selftest"]:
        return selftest()
    if len(argv) < 2:
        print("usage: handoff_size.py HANDOFF.md [--cap N]")
        return 2
    cap = int(argv[argv.index("--cap") + 1]) if "--cap" in argv else DEFAULT_CAP
    sizes = sized_files(Path(argv[1]))
    total, dropped = drop_order(sizes, cap)
    print(f"{total} bytes in {len(sizes)} named files; cap {cap}")
    for name in dropped:
        print(f"  drop {name} ({sizes[name]} bytes)")
    return 1 if total > cap else 0


def selftest() -> int:
    import tempfile
    root = Path(tempfile.mkdtemp())
    (root / "a.md").write_bytes(b"x" * 100)
    (root / "b.py").write_bytes(b"y" * 300)
    (root / "c.txt").write_bytes(b"z" * 50)
    handoff = root / "HANDOFF.md"
    handoff.write_text("Read a.md, b.py and c.txt, then gone.md.\n", encoding="utf-8")
    sizes = sized_files(handoff)
    total, dropped = drop_order(sizes, 200)
    bad = []
    bad += ["the byte sum is not the sum of the files"] * (total != 450)
    bad += ["a file that is not there was counted"] * ("gone.md" in sizes)
    bad += ["the largest file was not the first to drop"] * (dropped[:1] != ["b.py"])
    bad += ["what is left is over the cap"] * (total - sum(sizes[n] for n in dropped) > 200)
    bad += ["a handoff under the cap lost files"] * (drop_order(sizes, 1000)[1] != [])
    for item in bad:
        print("  " + item)
    print("HANDOFF SIZE FAILED" if bad else "HANDOFF SIZE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
