"""Compare one value per day from two independent sources and name the pattern of every disagreement.

    python compare_series.py A.csv:close B.csv:c [--tol 0.5] [--date-col date]

Each argument is FILE:COLUMN (CSV with a header). The date column is found per file by name (date, t, timestamp, ...;
--date-col forces one) and its first 10 characters are used, so 2026-09-15T04:00:00Z and 2026-09-15 meet.
Output: days in both, how many agree within --tol percent, then each run of consecutive disagreeing days with its pattern:
  factor N      the ratio sits at a round split factor (2, 3, 4, 5, 8, 10, 20, 50 ... or 1/N) on every day of the run:
                one side was not adjusted for a split (VWAV 2026-09-15/16: Yahoo 20x too low, Alpaca right)
  one-day       a single day off, the neighbours agree: a bad print on one side
  offset        a run of small steady differences (< 5%): the sources define the number differently (IEX vs SIP volume,
                close vs official close, adjusted vs raw for dividends)
  drift         anything else: look by hand
Exit 0 always (a comparison is a report, not a verdict); exit 2 on bad arguments.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

FACTORS = [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 100, 200]
FACTOR_TOL = 0.02          # a ratio within 2% of a factor counts as that factor


DATE_NAMES = ("date", "Date", "t", "timestamp", "time", "day")


def load(spec: str, date_col: str | None = None) -> dict[str, float]:
    """{YYYY-MM-DD: value}. The date column is `date_col`, else the first header named like a date (DATE_NAMES)."""
    path, _, col = spec.rpartition(":")
    if not path or not col:
        raise ValueError(f"expected FILE:COLUMN, got {spec!r}")
    out: dict[str, float] = {}
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        names = reader.fieldnames or []
        found = date_col or next((n for n in DATE_NAMES if n in names), None)
        if found is None or found not in names:
            raise ValueError(f"{path}: no date column {found or DATE_NAMES}; its header is {names}")
        if col not in names:
            raise ValueError(f"{path}: no column {col!r}; its header is {names}")
        date_col = found
        for row in reader:
            try:
                out[row[date_col][:10]] = float(row[col])
            except (KeyError, TypeError, ValueError):
                continue
    return out


def factor_of(ratio: float) -> int | None:
    """N (or -N for 1/N) when the ratio is within FACTOR_TOL of a split factor, else None."""
    for n in FACTORS:
        if abs(ratio / n - 1) <= FACTOR_TOL:
            return n
        if abs(ratio * n - 1) <= FACTOR_TOL:
            return -n
    return None


def runs(days: list[str], bad: set[str]) -> list[list[str]]:
    """Consecutive (in the shared calendar) disagreeing days grouped together."""
    out: list[list[str]] = []
    for i, d in enumerate(days):
        if d not in bad:
            continue
        if out and days.index(out[-1][-1]) == i - 1:
            out[-1].append(d)
        else:
            out.append([d])
    return out


def pattern(run: list[str], a: dict[str, float], b: dict[str, float]) -> str:
    ratios = [a[d] / b[d] for d in run]
    factors = {factor_of(r) for r in ratios}
    if len(factors) == 1 and None not in factors:
        n = factors.pop()
        assert n is not None
        return f"factor {n}" if n > 0 else f"factor 1/{-n}"
    if len(run) == 1:
        return "one-day"
    if all(abs(r - 1) < 0.05 for r in ratios) and max(ratios) - min(ratios) < 0.01:
        return "offset"
    return "drift"


def compare(a: dict[str, float], b: dict[str, float], tol: float) -> dict:
    days = sorted(d for d in a if d in b and a[d] > 0 and b[d] > 0)
    bad = {d for d in days if 100 * abs(a[d] - b[d]) / b[d] > tol}
    found = [{"from": r[0], "to": r[-1], "days": len(r), "pattern": pattern(r, a, b),
              "ratio": round(a[r[0]] / b[r[0]], 4)} for r in runs(days, bad)]
    return {"both": len(days), "agree": len(days) - len(bad), "runs": found}


def _selftest() -> bool:
    """Hermetic, synthetic CSVs in a temp dir: `python compare_series.py --selftest` (exit 0 = all pass)."""
    import contextlib
    import io
    import shutil
    import tempfile

    days = [f"2026-09-{d:02d}" for d in range(1, 13)]
    base = {d: 100.0 + i for i, d in enumerate(days)}
    checks: dict[str, bool] = {}
    same = compare(base, dict(base), 0.5)
    checks["two agreeing sources: every shared day agrees, no runs"] = same == {"both": 12, "agree": 12, "runs": []}
    a = dict(base)
    for d in days[2:4]:
        a[d] = base[d] / 20                              # planted unadjusted split on A
    a[days[6]] = base[days[6]] * 1.3                      # planted one-day bad print
    for d in days[9:12]:
        a[d] = base[d] * 1.01                            # planted steady 1% definition offset
    r = compare(a, base, 0.5)
    pats = [(x["from"], x["days"], x["pattern"]) for x in r["runs"]]
    checks["planted disagreements are all caught (6 planted days, 6 of 12 agree)"] = r["both"] == 12 and r["agree"] == 6
    checks["planted split: 2-day run named 'factor 1/20'"] = (days[2], 2, "factor 1/20") in pats
    checks["planted bad print: named 'one-day'"] = (days[6], 1, "one-day") in pats
    checks["planted steady 1% gap: named 'offset'"] = (days[9], 3, "offset") in pats
    wild = dict(base)
    wild[days[0]], wild[days[1]] = base[days[0]] * 1.3, base[days[1]] * 0.6
    checks["mixed ratios over consecutive days: named 'drift'"] = [x["pattern"] for x in compare(wild, base, 0.5)
                                                                    ["runs"]] == ["drift"]
    checks["factor_of: within 2% of a factor (2.03 -> 2, 0.5 -> 1/2), 2.1 and 1.0 -> None"] = (
        factor_of(2.03) == 2 and factor_of(0.5) == -2 and factor_of(2.1) is None and factor_of(1.0) is None)
    tmp = Path(tempfile.mkdtemp(prefix="compare_series_selftest_"))
    try:
        fa, fb, fc = tmp / "a.csv", tmp / "b.csv", tmp / "c.csv"
        fa.write_text("timestamp,close\n" + "".join(f"{d}T04:00:00Z,{a[d]}\n" for d in days), encoding="utf-8")
        fb.write_text("date,c\n" + "".join(f"{d},{base[d]}\n" for d in days) + "2026-09-30,oops\n", encoding="utf-8")
        fc.write_text("when,c\n2026-09-01,1\n", encoding="utf-8")
        checks["load: ISO timestamps meet plain dates; a bad value row is skipped"] = (
            load(f"{fa}:close") == a and load(f"{fb}:c") == base)
        bad_col = bad_date = False
        try:
            load(f"{fb}:nope")
        except ValueError:
            bad_col = True
        try:
            load(f"{fc}:c")
        except ValueError:
            bad_date = True
        checks["load: a missing value column or date column raises (never silently empty)"] = (
            bad_col and bad_date and load(f"{fc}:c", "when") == {"2026-09-01": 1.0})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([f"{fa}:close", f"{fb}:c", "--tol", "0.5"])
            rc_usage = main([f"{fa}:close"])
            rc_bad = main([f"{fa}:close", f"{fb}:nope"])
        out = buf.getvalue()
        checks["CLI: report exits 0 and names the split; usage and bad column exit 2"] = (
            rc == 0 and rc_usage == 2 and rc_bad == 2 and "12 days in both; 6 agree" in out and "factor 1/20" in out)
    except Exception as e:
        checks[f"selftest crashed: {type(e).__name__}: {e}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return all(checks.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    specs = [x for x in argv if not x.startswith("--") and (argv.index(x) == 0 or not argv[argv.index(x) - 1].startswith("--"))]
    if len(specs) != 2:
        print(__doc__)
        return 2
    tol = float(argv[argv.index("--tol") + 1]) if "--tol" in argv else 0.5
    date_col = argv[argv.index("--date-col") + 1] if "--date-col" in argv else None
    try:
        a, b = load(specs[0], date_col), load(specs[1], date_col)
    except (OSError, ValueError) as e:
        print(f"cannot read: {e}")
        return 2
    r = compare(a, b, tol)
    pct = 100 * r["agree"] / r["both"] if r["both"] else 0.0
    print(f"{r['both']} days in both; {r['agree']} agree within {tol}% ({pct:.2f}%)")
    for x in r["runs"]:
        span = x["from"] if x["days"] == 1 else f"{x['from']} .. {x['to']} ({x['days']} days)"
        print(f"  {span}: {x['pattern']} (first ratio A/B {x['ratio']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
