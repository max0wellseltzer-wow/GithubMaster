"""index.fuzzy: the 3 known names nearest a misspelt word, by edit distance of 2 or less.

Card 186, bred from index.sugram x information-retrieval-scientist (crossover): edit-distance 1 matches catch the typos
that sugram's exact grams miss.

    python -B fuzzy.py <word>            prints up to 3 names, nearest first, as "name distance"; nothing when none is within 2
    python -B fuzzy.py --prefix <letters>  up to 8 names starting with the letters, by bisect over the sorted names file
    python -B fuzzy.py --sort            sorts names.txt in place, dropping blanks and repeats
    python -B fuzzy.py --build [dir]     writes names.txt (sorted) from the file stems under dir (default cwd), skipping dot and cache folders
    python -B fuzzy.py --selftest

Reads names.txt in the git folder (one name per line, never tracked); prefix.py's --sort keeps it sorted. A name whose
length differs by more than 2 is skipped without measuring. Cost every session: 0 at start; one run per call.
Measured: not measured.
Carries the sorted-prefix lookup (--prefix, --sort) from index.prefix (folded 2026-12-18); it refuses an unsorted file.
Also --build, so names.txt no longer needs a piece that writes it. Cost the same: one run per call.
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

LIMIT, TOP = 2, 3


def edits(a: str, b: str, cap: int) -> int:
    """Levenshtein distance, or cap + 1 as soon as every cell of a row passes cap."""
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def nearest(names: list, word: str) -> list:
    close = []
    for name in names:
        if abs(len(name) - len(word)) > LIMIT:
            continue
        gap = edits(word, name, LIMIT)
        if gap <= LIMIT:
            close.append((gap, name))
    return [(name, gap) for gap, name in sorted(close)[:TOP]]


def lookup(names: list, letters: str) -> list:
    if names != sorted(names):
        raise SystemExit("REFUSED: names file is not sorted; run fuzzy.py --sort")
    spot, found = bisect.bisect_left(names, letters), []
    while spot < len(names) and names[spot].startswith(letters) and len(found) < 8:
        found.append(names[spot])
        spot += 1
    return found


def sort_file(path: Path) -> None:
    names = sorted({x.strip() for x in path.read_text(encoding="utf-8").splitlines() if x.strip()})
    path.write_text("".join(n + "\n" for n in names), encoding="utf-8")


def build(root: Path, path: Path) -> int:
    found = set()
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__" and d != "node_modules"]
        found.update(Path(f).stem for f in files if Path(f).stem)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(n + "\n" for n in sorted(found)), encoding="utf-8")
    return len(found)


def selftest() -> int:
    bad = []
    pre = ["apple", "pinch", "pine", "pinecone", "pint", "plum"]
    bad += ["the prefix list was wrong"] * (lookup(pre, "pin") != ["pinch", "pine", "pinecone", "pint"])
    bad += ["a prefix with no match printed names"] * (lookup(pre, "zz") != [])
    try:
        lookup(["b", "a"], "a")
        bad.append("an unsorted file was answered from")
    except SystemExit:
        pass
    tmp = Path(tempfile.mkdtemp())
    (tmp / "src").mkdir()
    (tmp / "src" / "zeta.py").write_text("", encoding="utf-8")
    (tmp / "alpha.md").write_text("", encoding="utf-8")
    (tmp / ".git").mkdir()
    (tmp / ".git" / "hidden.txt").write_text("", encoding="utf-8")
    out = tmp / "out" / "names.txt"
    build(tmp, out)
    bad += ["--build did not write the sorted stems"] * (out.read_text(encoding="utf-8") != "alpha\nzeta\n")
    out.write_text("b\na\na\n\n", encoding="utf-8")
    sort_file(out)
    bad += ["--sort was wrong"] * (out.read_text(encoding="utf-8") != "a\nb\n")
    names = ["index", "inde", "words", "sugram", "prefix", "fuzzy"]
    got = [name for name, _ in nearest(names, "indx")]
    bad += ["the misspelt word did not find index"] * ("index" not in got)
    bad += ["a name 3 edits away was returned"] * ("words" in got)
    bad += ["more than 3 names were returned"] * (len(got) > 3)
    bad += ["sugram was not the first answer for sugrm"] * (nearest(names, "sugrm")[:1] != [("sugram", 1)])
    bad += ["a far word printed names"] * (nearest(names, "zzzzzzzz") != [])
    bad += ["edit distance is wrong"] * (edits("kitten", "sitting", 9) != 3)
    return kit.report("INDEX FUZZY", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    path = kit.home(kit.root({"cwd": os.getcwd()})) / "names.txt"
    if a[:1] == ["--build"]:
        print(f"{build(Path(a[1] if len(a) > 1 else os.getcwd()), path)} names written to {path}")
        sys.exit(0)
    if a[:1] == ["--sort"]:
        sort_file(path)
        sys.exit(0)
    if a[:1] == ["--prefix"] and len(a) == 2:
        try:
            found = lookup(path.read_text(encoding="utf-8").splitlines(), a[1])
        except OSError:
            found = []
        print("\n".join(found)) if found else None
        sys.exit(0)
    if len(a) != 1:
        sys.exit("usage: fuzzy.py <word> | --prefix <letters> | --sort | --build [dir] | --selftest")
    try:
        names = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        names = []
    found = nearest(names, a[0])
    print("\n".join(f"{name} {gap}" for name, gap in found)) if found else None
