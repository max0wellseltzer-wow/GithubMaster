"""projection_shift - one composite score, four normalizations, measured ranking distortion (backs projection-shift).

Combining several metrics needs a projection onto a common scale. This lens builds the same equal-weight composite
under four of them - z-score, min-max, rank and percent-of-max (x / max|x|) - with columns whose name says
lower-is-better (drawdown, dd, turnover, cost, vol, risk, loss, fee) entering with a minus sign (override with
lower=a;b). It reports each projection's leader and order, Kendall tau between every pair of orders, and the
pair that disagrees most. Different leaders mean the normalization, not the data, picked the winner.

    python projection_shift.py <items.json|table.csv> [--opt lower=drawdown;turnover] [--json]
    python projection_shift.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, ranks, report, run_cli, view, zscores  # noqa: E402

KINDS = {"items", "table"}
LOWER = re.compile(r"drawdown|\bdd\b|turnover|cost|vol|risk|loss|fee", re.I)


def _minmax(x):
    lo, hi = min(x), max(x)
    return [0.0 if hi == lo else (v - lo) / (hi - lo) for v in x]


def _pct(x):
    m = max(abs(v) for v in x)
    return [0.0 if m == 0 else v / m for v in x]


PROJ = {"z-score": zscores, "min-max": _minmax, "rank": ranks, "pct-of-max": _pct}


def tau(a, b):
    n, s = len(a), 0
    for i in range(n):
        for j in range(i + 1, n):
            s += ((a[i] > a[j]) - (a[i] < a[j])) * ((b[i] > b[j]) - (b[i] < b[j]))
    return s / (n * (n - 1) / 2)


def apply(subject, kind=None, lower=None, **opts) -> dict:
    k, rows = load_subject(subject, kind)
    if k not in KINDS or len(rows) < 3:
        raise ValueError(f"projection-shift reads 3+ items or table rows, not {k}")
    num = [c for c in rows[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in rows)]
    if len(num) < 2:
        raise ValueError("need 2+ numeric columns to combine")
    key = next((c for c in rows[0] if isinstance(rows[0][c], str) and len({str(r[c]) for r in rows}) == len(rows)), None)
    names = [str(r[key]) if key else f"#{i}" for i, r in enumerate(rows)]
    low = set(str(lower).split(";")) if lower else {c for c in num if LOWER.search(c)}
    scores = {}
    for p, fn in PROJ.items():
        cols = {c: fn([float(r[c]) for r in rows]) for c in num}
        scores[p] = [sum((-1 if c in low else 1) * cols[c][i] for c in num) for i in range(len(rows))]
    findings = []
    for p, sc in scores.items():
        order = sorted(range(len(rows)), key=lambda i: -sc[i])
        findings.append({"what": f"{p:<10} leader {names[order[0]]}; order " + " > ".join(names[i] for i in order),
                         "projection": p, "leader": names[order[0]], "order": [names[i] for i in order]})
    ps = list(PROJ)
    pairs = [(a, b, tau(scores[a], scores[b])) for i, a in enumerate(ps) for b in ps[i + 1:]]
    pairs.sort(key=lambda t: t[2])
    for a, b, t in pairs:
        findings.append({"what": f"{a} vs {b}: Kendall tau {t:+.2f}", "pair": [a, b], "tau": round(t, 3)})
    leaders = {f["leader"] for f in findings if "leader" in f}
    a, b, t = pairs[0]
    return view("projection-shift", k, findings, f"{len(leaders)} distinct leader(s) across 4 projections; worst pair "
                f"{a} vs {b} tau {t:+.2f}; lower-is-better: {', '.join(sorted(low)) or 'none'}",
                leaders=sorted(leaders), min_tau=round(t, 3), lower=sorted(low))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe: drawdown and turnover read as lower-is-better"] = v["stats"]["lower"] == ["drawdown", "turnover"]
    ok["probe: 4 projections and 6 pairs"] = sum("projection" in f for f in v["findings"]) == 4 and sum("tau" in f for f in v["findings"]) == 6
    ok["tau: identical orders +1, reversed -1"] = tau([1, 2, 3], [5, 6, 7]) == 1.0 and tau([1, 2, 3], [3, 2, 1]) == -1.0
    off = [{"n": "A", "x": 100, "y": 0.5}, {"n": "B", "x": 101, "y": 0.3}, {"n": "C", "x": 102, "y": 0.0}]
    lead = {f["projection"]: f["leader"] for f in apply(off)["findings"] if "projection" in f}
    ok["planted: an offset column lets pct-of-max crown A while min-max crowns B"] = lead["pct-of-max"] == "A" and lead["min-max"] == "B"
    agree = apply([{"n": "a", "x": 1, "y": 10}, {"n": "b", "x": 2, "y": 20}, {"n": "c", "x": 3, "y": 30}])
    ok["planted: concordant columns give tau +1 everywhere"] = agree["stats"]["min_tau"] == 1.0
    try:
        apply([{"n": "a", "x": 1}, {"n": "b", "x": 2}, {"n": "c", "x": 3}])
        ok["planted bad input (one numeric column) is refused"] = False
    except ValueError:
        ok["planted bad input (one numeric column) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("projection-shift", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
