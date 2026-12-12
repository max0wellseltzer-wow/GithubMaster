"""The life of the always-loaded file (Max's global CLAUDE.md, the 'genome'), read from the dated copies snapshot.ps1 left in
brain/_archive/. For each copy: how many lines it had, how many were new or dropped against the copy before, and how many lines of
the first copy still stand word for word. Then the lines the big trim removed and the lines that grew back. Reads only.
Run: python -I -B brain/ideas/2026-11-05_poking-the-brain/genome_history.py"""
import re
import sys
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[2]


def lines(path):
    return [re.sub(r"\s+", " ", x.strip()) for x in path.read_text(encoding="utf8", errors="replace").splitlines() if x.strip()]


def stamp(path):
    """Sort key: date, then clock time. A copy named without a time (2026-10-27_global-CLAUDE.md) is the first of its day."""
    parts = path.name.split("_")
    return (parts[0], parts[1] if parts[1].isdigit() else "0000")


def main():
    copies = sorted(BRAIN.glob("_archive/*global-CLAUDE.md"), key=stamp)
    live = BRAIN / "_me" / "global-CLAUDE.md"
    if not copies:
        print("no dated copies in brain/_archive")
        return 1
    versions = [("_".join(stamp(p)), lines(p), p.stat().st_size) for p in copies]
    versions.append(("live _me copy", lines(live), live.stat().st_size))
    first = set(versions[0][1])
    prev = None
    print("copy | lines | bytes | new | dropped | lines of the first copy still present")
    for name, ls, size in versions:
        s = set(ls)
        new = len(s - prev) if prev is not None else len(s)
        dropped = len(prev - s) if prev is not None else 0
        print(f"{name} | {len(ls)} | {size:,} | +{new} | -{dropped} | {len(first & s)}/{len(first)}")
        prev = s
    by = {name: set(ls) for name, ls, _ in versions}
    peak, trimmed, regrown = by.get("2026-10-31_1835", set()), by.get("2026-11-01_0142", set()), by.get("2026-11-02_1137", set())
    print(f"\nthe trim of 2026-11-01 01:42 removed {len(peak - trimmed)} lines and wrote {len(trimmed - peak)}; survived word for word: {sorted(trimmed & peak)}")
    print("\nremoved by the trim:")
    for x in sorted(peak - trimmed):
        print("  -", x[:120])
    print("\nwritten by the trim:")
    for x in sorted(trimmed - peak):
        print("  +", x[:120])
    print("\ngrown back by 2026-11-02 11:37 (OLD = stood in the 10-31 peak, NEW = never seen before):")
    for x in sorted(regrown - trimmed):
        print("  +", ("OLD " if x in peak else "NEW ") + x[:120])
    return 0


if __name__ == "__main__":
    sys.exit(main())
