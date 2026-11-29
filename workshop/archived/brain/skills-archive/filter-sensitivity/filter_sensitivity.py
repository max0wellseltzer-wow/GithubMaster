"""filter_sensitivity - rerun a verdict (mean excess, p) across a grid of universe floors; label FILTER-FRAGILE.

Input: one row per trade/event with an excess-return column, the columns the floors apply to (price,
dollar volume, listing age, ...), and optionally a cluster column (e.g. entry date) for a clustered p.
For every combination of floors the tool keeps rows with value >= floor on each filtered column and reports
n, clusters, mean excess, t and two-sided p (cluster-robust SE with G-1 df when --cluster is given, else
the plain one-sample t with n-1 df).

Verdict over the grid (cells with fewer than --min-n rows are INSUFFICIENT and ignored):
  FILTER-FRAGILE      significance flips across cells, or the mean's sign flips where either side is significant
  ROBUST-SIGNIFICANT  every cell significant with the same sign
  ROBUST-NULL         no cell significant (consistent no-edge)

    python filter_sensitivity.py trades.csv --ret excess --cluster date --floor close=0,5 --floor dollar_volume=0,1e6
    python filter_sensitivity.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
import random
import sys
from collections import defaultdict
from pathlib import Path


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1.0) < 3e-14:
            break
    return h


def _betai(a, b, x):
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def t_pvalue(t: float, df: float) -> float:
    """Two-sided Student-t p-value."""
    if df <= 0 or math.isnan(t):
        return float("nan")
    if math.isinf(t):
        return 0.0
    return _betai(df / 2.0, 0.5, df / (df + t * t))


def cell_stats(rets: list, clusters: list | None) -> dict:
    n = len(rets)
    if n < 2:
        return {"n": n, "g": 0, "mean": float("nan"), "t": float("nan"), "p": float("nan")}
    mu = sum(rets) / n
    if clusters is None:
        var = sum((r - mu) ** 2 for r in rets) / (n - 1)
        se, df, g = math.sqrt(var / n), n - 1, n
    else:
        sums = defaultdict(float)
        for r, c in zip(rets, clusters):
            sums[c] += r - mu
        g = len(sums)
        if g < 2:
            return {"n": n, "g": g, "mean": mu, "t": float("nan"), "p": float("nan")}
        se = math.sqrt(sum(s * s for s in sums.values()) * g / (g - 1)) / n
        df = g - 1
    t = mu / se if se > 0 else (0.0 if mu == 0 else math.copysign(math.inf, mu))
    return {"n": n, "g": g, "mean": mu, "t": t, "p": t_pvalue(t, df)}


def sweep(rows: list, ret: str, floors: dict, cluster: str | None = None, alpha: float = 0.05,
          min_n: int = 30) -> dict:
    cols = list(floors)
    cells = []
    for combo in itertools.product(*(floors[c] for c in cols)):
        keep = [r for r in rows if all(float(r[c]) >= f for c, f in zip(cols, combo))]
        st = cell_stats([float(r[ret]) for r in keep], [r[cluster] for r in keep] if cluster else None)
        st["floors"] = dict(zip(cols, combo))
        st["status"] = ("INSUFFICIENT" if st["n"] < min_n or math.isnan(st["p"])
                        else ("SIG" if st["p"] < alpha else "ns"))
        cells.append(st)
    return {"cells": cells, "alpha": alpha, "min_n": min_n, **judge(cells)}


def judge(cells: list) -> dict:
    ok = [c for c in cells if c["status"] != "INSUFFICIENT"]
    if not ok:
        return {"verdict": "INSUFFICIENT", "why": "no cell has enough rows"}
    sig = [c for c in ok if c["status"] == "SIG"]
    reasons = []
    if sig and len(sig) < len(ok):
        reasons.append(f"significance flips: {len(sig)} of {len(ok)} cells significant")
    for a, b in itertools.combinations(ok, 2):
        if a["mean"] * b["mean"] < 0 and (a["status"] == "SIG" or b["status"] == "SIG"):
            reasons.append(f"sign flips between {a['floors']} ({a['mean']:+.4g}) and {b['floors']} ({b['mean']:+.4g})")
            break
    if reasons:
        return {"verdict": "FILTER-FRAGILE", "why": "; ".join(reasons)}
    if sig:
        return {"verdict": "ROBUST-SIGNIFICANT", "why": f"all {len(ok)} cells significant, same sign"}
    return {"verdict": "ROBUST-NULL", "why": f"none of {len(ok)} cells significant"}


def render(res: dict) -> str:
    keys = list(res["cells"][0]["floors"]) if res["cells"] else []
    out = ["  ".join(f"{k:>14}" for k in keys) + f" {'n':>7} {'clusters':>8} {'mean':>11} {'t':>7} {'p':>7}  status"]
    for c in res["cells"]:
        out.append("  ".join(f"{c['floors'][k]:>14g}" for k in keys)
                   + f" {c['n']:>7} {c['g']:>8} {c['mean']:>+11.5g} {c['t']:>7.2f} {c['p']:>7.3f}  {c['status']}")
    out.append(f"VERDICT: {res['verdict']} - {res['why']} (alpha {res['alpha']}, min n {res['min_n']})")
    return "\n".join(out)


def _parse_floor(spec: str):
    col, _, vals = spec.partition("=")
    if not col or not vals:
        raise ValueError(f"--floor wants col=v1,v2,... got {spec!r}")
    return col, [float(v) for v in vals.split(",")]


def _world(seed: int, edge_cheap: float, edge_all: float, n: int = 4000) -> list:
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        price = math.exp(rng.uniform(0, 5))                      # ~1 .. 150
        dv = price * math.exp(rng.uniform(8, 16))
        cheap = price < 5 or dv < 1e6
        r = rng.gauss(0, 0.02) + edge_all + (edge_cheap if cheap else 0.0)
        rows.append({"excess": r, "close": price, "dollar_volume": dv, "date": f"d{i % 250}"})
    return rows


def _selftest() -> int:
    res_ok = []

    def check(ok, what):
        res_ok.append(ok)
        print(("PASS " if ok else "FAIL ") + what)

    check(abs(t_pvalue(2.776445, 4) - 0.05) < 1e-4, "t(4) two-sided p at 2.776 is 0.05 (textbook)")
    check(abs(t_pvalue(1.959964, 1e7) - 0.05) < 1e-4, "large-df t p matches the normal 1.96")
    def c(mean, status):
        return {"mean": mean, "status": status, "floors": {"x": mean}}
    j = judge([c(0.01, "SIG"), c(0.012, "SIG"), c(0.002, "ns")])
    check(j["verdict"] == "FILTER-FRAGILE", "one ns cell among significant ones is FRAGILE")
    j = judge([c(0.01, "SIG"), c(-0.004, "ns")])
    check("sign flips" in j["why"], "a sign flip against a significant cell is named in the reason")
    check(judge([c(0.01, "SIG"), c(-0.01, "SIG")])["verdict"] == "FILTER-FRAGILE", "both significant, opposite signs")
    check(judge([c(0.01, "ns"), c(-0.01, "ns")])["verdict"] == "ROBUST-NULL", "insignificant sign wobble is not fragile")
    floors = {"close": [0, 5], "dollar_volume": [0, 1e6]}
    r = sweep(_world(1, 0.004, 0.0), "excess", floors, cluster="date")
    check(r["verdict"] == "FILTER-FRAGILE", f"edge only in cheap/illiquid names -> {r['verdict']}")
    r = sweep(_world(2, 0.0, 0.003), "excess", floors, cluster="date")
    check(r["verdict"] == "ROBUST-SIGNIFICANT", f"edge everywhere -> {r['verdict']}")
    r = sweep(_world(3, 0.0, 0.0), "excess", floors, cluster="date")
    check(r["verdict"] == "ROBUST-NULL", f"no edge anywhere -> {r['verdict']}")
    # clustering: a shared daily shock makes the clustered p larger than the naive p
    rng = random.Random(9)
    shock = {f"d{k}": rng.gauss(0, 0.02) for k in range(40)}
    rows = [{"excess": shock[f"d{i % 40}"] + rng.gauss(0, 0.005), "d": f"d{i % 40}"} for i in range(2000)]
    naive = cell_stats([x["excess"] for x in rows], None)
    clus = cell_stats([x["excess"] for x in rows], [x["d"] for x in rows])
    check(abs(clus["t"]) < abs(naive["t"]) / 3,
          f"same-day shocks: clustered |t| {abs(clus['t']):.2f} far below naive |t| {abs(naive['t']):.2f}")
    r = sweep(_world(1, 0.004, 0.0, n=40), "excess", floors, min_n=30)
    check(any(c["status"] == "INSUFFICIENT" for c in r["cells"]), "thin cells are marked INSUFFICIENT, not judged")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "t.csv"
        w = _world(1, 0.004, 0.0, n=300)
        with open(p, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=list(w[0]))
            wr.writeheader()
            wr.writerows(w)
        rc = main([str(p), "--ret", "excess", "--floor", "close=0,5", "--cluster", "date"])
        check(rc in (0, 3), "CLI runs end to end on a CSV")
    print(f"{sum(res_ok)}/{len(res_ok)} passed")
    return 0 if all(res_ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--ret", default="excess", help="excess-return column")
    ap.add_argument("--floor", action="append", default=[], help="col=v1,v2,... (repeatable)")
    ap.add_argument("--cluster", help="cluster column for a clustered p (e.g. entry date)")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--min-n", type=int, default=30)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.csv or not a.floor:
        ap.error("give a CSV and at least one --floor col=v1,v2")
    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    floors = dict(_parse_floor(s) for s in a.floor)
    missing = [c for c in [a.ret, *floors, *([a.cluster] if a.cluster else [])] if rows and c not in rows[0]]
    if missing:
        ap.error(f"columns not in CSV: {missing}")
    res = sweep(rows, a.ret, floors, a.cluster, a.alpha, a.min_n)
    print(render(res))
    return 3 if res["verdict"] == "FILTER-FRAGILE" else 0


if __name__ == "__main__":
    sys.exit(main())
