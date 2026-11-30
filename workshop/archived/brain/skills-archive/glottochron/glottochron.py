"""glottochron.py - date when two copies of a text split, from the lines they still share.

Glottochronology (Swadesh, Lees 1950s) dates the split of two languages from the share c of core words they still
have in common: each language keeps a word with probability r per unit time, independently, so c = r^(2t) and
t = ln(c) / (2 ln r). Two copies of one file that drift apart independently (a skill's repo copy and its global
copy, a script pasted into two projects, two branches' configs) follow the same arithmetic with LINES as words:
  c = shared lines (multiset, stripped, blank lines ignored) / sqrt(lines in A x lines in B)
  r = per-day line retention: given (--retention 0.995) or calibrated from a pair of known age
      (--calibrate A0 B0 DAYS: r = c0 ** (1 / (2 DAYS)))
  t = ln(c) / (2 ln r) days, with a 95% interval from the binomial error on c.
ONE-SIDED is flagged when one copy contains the whole other one: that is growth on one side, not mutual drift,
and the date is meaningless (say so; use git history instead if there is any).

    python glottochron.py A B --retention 0.995
    python glottochron.py DIR_A DIR_B --retention 0.995 [--glob "*.md"]     # every file present in both, oldest split first
    python glottochron.py A B --calibrate A0 B0 30
    python glottochron.py --selftest
Read-only. Exit 0 on success, 2 bad input.
"""
from __future__ import annotations

import argparse
import math
import sys
from collections import Counter
from pathlib import Path


def lines_of(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    return [l.strip() for l in text.splitlines() if l.strip()]


def shared_fraction(a, b):
    ca, cb = Counter(a), Counter(b)
    shared = sum((ca & cb).values())
    n = math.sqrt(len(a) * len(b)) if a and b else 0.0
    one_sided = bool(a and b) and len(a) != len(b) and shared == min(len(a), len(b))
    return (shared / n if n else 0.0), n, one_sided


def split_days(c, r):
    if not 0 < r < 1:
        raise ValueError("retention must be in (0, 1)")
    if c >= 1:
        return 0.0
    if c <= 0:
        return math.inf
    return math.log(c) / (2 * math.log(r))


def date_split(a, b, r, z=1.96):
    c, n, one = shared_fraction(a, b)
    t = split_days(c, r)
    if n:
        half = z * math.sqrt(max(c * (1 - c), 0.0) / n)
        lo_c, hi_c = min(1.0, c + half), max(0.0, c - half)
        lo, hi = split_days(lo_c, r), split_days(hi_c, r)
    else:
        lo = hi = math.inf
    return {"shared_fraction": c, "lines": n, "days": t, "days_lo": lo, "days_hi": hi, "one_sided": one}


def calibrate(a0, b0, days):
    c0, _, _ = shared_fraction(a0, b0)
    if not 0 < c0 < 1 or days <= 0:
        raise ValueError("calibration pair must share some but not all lines, and days > 0")
    return c0 ** (1.0 / (2 * days))


def _fmt(x):
    return "inf" if math.isinf(x) else f"{x:.1f}"


def _drift(lines, r, days, rng, tag):
    out = list(lines)
    for d in range(days):
        out = [l if rng.random() < r else f"{tag}-{d}-{rng.random():.12f}" for l in out]
    return out


def _selftest() -> int:
    import random
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    rng = random.Random(11)
    root = [f"line {i}" for i in range(600)]
    a, b = _drift(root, 0.99, 20, rng, "a"), _drift(root, 0.99, 20, rng, "b")
    res = date_split(a, b, 0.99)
    check("recovers a 20-day split within 15%", abs(res["days"] - 20) <= 3)
    check("interval covers the truth", res["days_lo"] <= 20 <= res["days_hi"])
    check("identical copies split 0 days ago", date_split(root, root, 0.99)["days"] == 0.0)
    check("nothing shared is beyond range", math.isinf(date_split(["x"], ["y"], 0.99)["days"]))
    a0, b0 = _drift(root, 0.98, 10, rng, "c"), _drift(root, 0.98, 10, rng, "d")
    check("calibration recovers retention", abs(calibrate(a0, b0, 10) - 0.98) < 0.004)
    check("one-sided growth flagged", date_split(root, root + ["new 1", "new 2"], 0.99)["one_sided"])
    check("mutual drift not flagged one-sided", not res["one_sided"])
    check("multiset sharing counts duplicates once each", shared_fraction(["x", "x", "y"], ["x", "y", "y"])[0]
          == 2 / 3)
    check("unequal lengths use the geometric mean", abs(shared_fraction(["a", "b"], ["a", "b", "c", "d"])[0]
                                                        - 2 / math.sqrt(8)) < 1e-12)
    check("shorter split is younger", date_split(_drift(root, 0.99, 5, rng, "e"), _drift(root, 0.99, 5, rng, "f"),
                                                 0.99)["days"] < res["days"])
    try:
        split_days(0.5, 1.0)
        check("refuses retention 1", False)
    except ValueError:
        check("refuses retention 1", True)
    with tempfile.TemporaryDirectory() as td:
        d1, d2 = Path(td) / "repo", Path(td) / "global"
        for d in (d1, d2):
            (d / "s").mkdir(parents=True)
        (d1 / "s" / "SKILL.md").write_bytes(("\n\n".join(a) + "\n").encode("utf-8"))      # LF, blank lines
        (d2 / "s" / "SKILL.md").write_bytes("\r\n".join(b).encode("utf-8"))               # CRLF
        (d1 / "only.md").write_text("x", encoding="utf-8")
        rows = pairs(d1, d2, "*.md")
        check("directory mode pairs files present in both, CRLF-insensitive", [p for p, _ in rows] == ["s/SKILL.md"]
              and abs(date_split(*rows[0][1], 0.99)["days"] - res["days"]) < 1e-9)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def pairs(d1, d2, glob):
    d1, d2 = Path(d1), Path(d2)
    out = []
    for f in sorted(d1.rglob(glob)):
        rel = f.relative_to(d1).as_posix()
        g = d2 / rel
        if f.is_file() and g.is_file():
            out.append((rel, (lines_of(f), lines_of(g))))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--retention", type=float)
    ap.add_argument("--calibrate", nargs=3, metavar=("A0", "B0", "DAYS"))
    ap.add_argument("--glob", default="*")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if len(a.paths) != 2:
        ap.error("two files or two directories required")
    try:
        r = calibrate(lines_of(a.calibrate[0]), lines_of(a.calibrate[1]), float(a.calibrate[2])) if a.calibrate \
            else a.retention
        if r is None:
            raise ValueError("give --retention R (per day) or --calibrate A0 B0 DAYS")
        p, q = Path(a.paths[0]), Path(a.paths[1])
        items = pairs(p, q, a.glob) if p.is_dir() and q.is_dir() else [(p.name, (lines_of(p), lines_of(q)))]
        rows = [(rel, date_split(x, y, r)) for rel, (x, y) in items]
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(f"retention {r:.5f} per day; t = ln(c) / (2 ln r)")
    for rel, s in sorted(rows, key=lambda x: -x[1]["days"]):
        flag = "  ONE-SIDED (one copy contains the other: growth, not drift - no date)" if s["one_sided"] else ""
        print(f"{_fmt(s['days']):>7} days [{_fmt(s['days_lo'])}-{_fmt(s['days_hi'])}]  shared {s['shared_fraction']:.1%}"
              f"  {rel}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
