"""index.prefix: lists up to 8 known names that start with the letters typed, by binary search over a sorted names file.

Card 185, bred from index.sugram x skills-index (graft): a sorted prefix table gives name completion in one lookup
where sugram scans every gram.

    python -B prefix.py <letters>        prints up to 8 names, one per line; nothing when none match
    python -B prefix.py --sort           sorts the names file in place (one name per line), dropping blanks and repeats
    python -B prefix.py --selftest

The names file is names.txt in the git folder, never tracked. The lookup refuses an unsorted file rather than answer
from it. Builds the core only: the file is read whole and then bisected; it does not seek by byte offset. Cost every
session: 0 at start; one run per call. Measured: not measured.
"""

import bisect
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

MAX = 8


def load(path: Path) -> list:
    try:
        names = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    if names != sorted(names):
        raise SystemExit("REFUSED: names file is not sorted; run prefix.py --sort")
    return names


def lookup(names: list, letters: str) -> list:
    spot, found = bisect.bisect_left(names, letters), []
    while spot < len(names) and names[spot].startswith(letters) and len(found) < MAX:
        found.append(names[spot])
        spot += 1
    return found


def sort_file(path: Path) -> None:
    names = sorted({line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()})
    path.write_text("".join(name + "\n" for name in names), encoding="utf-8")


def selftest() -> int:
    bad, folder = [], Path(tempfile.mkdtemp())
    path = folder / "names.txt"
    words = ["apple", "pinch", "pine", "pinecone", "pint", "plum", "pine", ""] + [f"ab{n:02d}" for n in range(12)]
    path.write_text("\n".join(words) + "\n", encoding="utf-8")
    sort_file(path)
    names = load(path)
    bad += ["the prefix list was wrong"] * (lookup(names, "pin") != ["pinch", "pine", "pinecone", "pint"])
    bad += ["a prefix with no match printed names"] * (lookup(names, "zz") != [])
    bad += ["more than 8 names were printed"] * (len(lookup(names, "ab")) != 8)
    path.write_text("zeta\nalpha\n", encoding="utf-8")
    try:
        load(path)
        bad.append("an unsorted file was answered from")
    except SystemExit:
        pass
    return kit.report("INDEX PREFIX", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    path = kit.home(kit.root({"cwd": os.getcwd()})) / "names.txt"
    if a[:1] == ["--sort"]:
        sort_file(path)
    elif len(a) == 1:
        found = lookup(load(path), a[0])
        print("\n".join(found)) if found else None
    else:
        sys.exit("usage: prefix.py <letters> | --sort | --selftest")
