"""How fast the genome changes. snapshot.ps1 keeps a dated copy of the global CLAUDE.md in _archive/ each time it changes,
so the copies are the generations of the genome. Between consecutive copies this counts the lines added and removed (the
mutation rate) and finds flip-flops: lines that were added, removed and added again, which are rules Max has changed his
mind about more than once. A copy of 0 bytes is named EMPTY and left for a reader to judge: the first run of this
script called it a fault, and the council's verification showed it was Max's choice (commit 3d02ba80, 2026-11-03,
"Empty both CLAUDE.md stubs"; the full rules moved to _me/archive/startup_2026-11-03/), so the script no longer judges.

Usage: python -I -B brain/genome_drift.py [--top K] [--selftest]   reads only
"""
import datetime
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:_(\d{2})(\d{2}))?_global-CLAUDE\.md$")


def generations(root):
    gens = []
    for p in sorted(root.glob("_archive/*_global-CLAUDE.md")):
        m = STAMP.match(p.name)
        if m:
            label = m.group(1) + (f" {m.group(2)}:{m.group(3)}" if m.group(2) else "")
            gens.append((label, lines_of(p)))
    now = root / "_me" / "global-CLAUDE.md"
    if now.exists():
        gens.append(("now, _me/global-CLAUDE.md", lines_of(now)))
    return gens


def lines_of(p):
    return [x.strip() for x in p.read_text(encoding="utf8", errors="replace").splitlines() if x.strip()]


def drift(gens):
    """gens: [(label, lines)]. Rows (label, lines, added, removed) and flip-flops [(transitions, line)]."""
    sets = [(label, set(lines), len(lines)) for label, lines in gens]
    rows, prev = [], set()
    for i, (label, cur, n) in enumerate(sets):
        rows.append((label, n, len(cur - prev) if i else n, len(prev - cur)))
        prev = cur
    flips = []
    for line in set().union(*(s for _, s, _ in sets)) if sets else set():
        seq = [line in s for _, s, _ in sets]
        try:
            a = seq.index(True)
            b = seq.index(False, a)
            seq.index(True, b)
        except ValueError:
            continue
        flips.append((sum(1 for x, y in zip(seq, seq[1:]) if x != y), line))
    flips.sort(key=lambda t: (-t[0], t[1]))
    return rows, flips


def report(root, top=8):
    gens = generations(root)
    rows, flips = drift(gens)
    print(f"{'generation':26} {'lines':>5} {'+added':>7} {'-removed':>8}")
    for label, n, added, removed in rows:
        print(f"{label:26} {n:5} {added:7} {removed:8}" + ("   EMPTY: 0 bytes (a choice or a loss; git log on the file says which)" if n == 0 else ""))
    dates = [datetime.date.fromisoformat(r[0][:10]) for r in rows if STAMP.match(r[0][:10] + "_global-CLAUDE.md")]
    changes = sum(r[2] + r[3] for r in rows[1:])
    if len(dates) > 1:
        days = max(1, (dates[-1] - dates[0]).days)
        print(f"{len(rows)} generations over {days} days: {changes} line changes, {changes / days:.1f} a day")
    print(f"{len(flips)} flip-flops (a line removed and later put back); the top {min(top, len(flips))}:")
    for n, line in flips[:top]:
        print(f"  {n} changes  {line[:100]}")
    return rows, flips


def selftest():
    fails = []
    gens = [("g0", ["a", "b", "c"]), ("g1", ["a", "c", "d"]), ("g2", ["a", "b", "d"]), ("g3", ["a", "d"]), ("g4", [])]
    rows, flips = drift(gens)
    if [r[1:] for r in rows] != [(3, 3, 0), (3, 1, 1), (3, 1, 1), (2, 0, 1), (0, 0, 2)]:
        fails.append(f"lines, added and removed per generation: {rows}")
    if flips != [(3, "b")]:
        fails.append(f"b is the one flip-flop, with 3 transitions: {flips}")
    if drift([]) != ([], []):
        fails.append("no generations, no rows")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 3/3" if not fails else f"FAIL {3 - len(fails)}/3")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    report(ROOT, int(a[a.index("--top") + 1]) if "--top" in a else 8)
