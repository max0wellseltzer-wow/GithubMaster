"""influence_lens - which few observations is this result standing on? (backs the influence-lens skill).

Astronomy: gravitational lensing - one massive foreground object bends and magnifies everything behind it, so
what you "see" is dominated by that one lens, not the field. Here a statistic (mean, Sharpe, OLS slope,
correlation) can be the same: a handful of observations, dates or assets carry it.

Methods (from memory - verify):
  * Regression: leverage h_ii = x_i' (X'X)^-1 x_i (diagonal of the hat matrix, sum = p) and Cook's distance
        D_i = e_i^2 / (p s^2) * h_ii / (1 - h_ii)^2           (Cook 1977, Technometrics 19, 15)
    with the common rule of thumb D_i > 4/n as "influential".
  * Any statistic: jackknife (leave-one-out, Quenouille 1949 / Tukey 1958) empirical influence
        I_i = (n - 1) (theta_hat - theta_(-i)),    SE_jack = sqrt((n-1)/n * sum (theta_(-i) - mean)^2)
    optionally leaving out a whole GROUP (asset, date, venue) at a time.
  * Drop test: remove the top 1 / 5 / 10 points whose removal pulls the result hardest toward zero and recompute.
Verdict LENSED if dropping the top k (default 5) flips the sign or removes more than half the magnitude; else
ROBUST.

    from influence_lens import lens, ols_influence, STATS
    r = lens(returns, "sharpe")              # or "mean", or pairs [(x, y), ...] with "slope" / "corr"
    r = lens(rows, "slope", groups=assets)   # leave-one-ASSET-out
    python influence_lens.py data.csv --stat sharpe     # 1 column (mean/sharpe) or 2 columns x,y (slope/corr)
    python influence_lens.py --selftest
"""
from __future__ import annotations

import csv
import math
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "matrix-lite"))
from matrix_lite import inv, matmul, transpose  # noqa: E402


def _mean(v):
    return sum(v) / len(v)


def _sd(v):
    m = _mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def stat_mean(d):
    return _mean(d)


def stat_sharpe(d):
    s = _sd(d)
    return _mean(d) / s if s > 0 else 0.0


def stat_slope(d):
    xs, ys = [p[0] for p in d], [p[1] for p in d]
    mx, my = _mean(xs), _mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx > 0 else 0.0


def stat_corr(d):
    xs, ys = [p[0] for p in d], [p[1] for p in d]
    mx, my = _mean(xs), _mean(ys)
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den > 0 else 0.0


STATS = {"mean": stat_mean, "sharpe": stat_sharpe, "slope": stat_slope, "corr": stat_corr}


def _check(data):
    if len(data) < 3:
        raise ValueError("need at least 3 observations")
    for p in data:
        vals = p if isinstance(p, (tuple, list)) else (p,)
        if any(not math.isfinite(float(v)) for v in vals):
            raise ValueError("non-finite value in input (clean NaN/inf first)")


def ols_influence(X, y, intercept=True):
    """Leverage and Cook's distance for OLS y ~ X (X: list of rows, or a flat list for one regressor)."""
    X = [[float(r)] if not isinstance(r, (list, tuple)) else [float(v) for v in r] for r in X]
    _check(list(y))
    if intercept:
        X = [[1.0] + r for r in X]
    n, p = len(X), len(X[0])
    if n <= p:
        raise ValueError("need more observations than parameters")
    XtXi = inv(matmul(transpose(X), X))
    beta = [sum(XtXi[i][j] * sum(X[k][j] * y[k] for k in range(n)) for j in range(p)) for i in range(p)]
    e = [y[k] - sum(b * x for b, x in zip(beta, X[k])) for k in range(n)]
    s2 = sum(v * v for v in e) / (n - p)
    h = [sum(X[k][i] * XtXi[i][j] * X[k][j] for i in range(p) for j in range(p)) for k in range(n)]
    cook = [(e[k] ** 2 / (p * s2)) * h[k] / (1 - h[k]) ** 2 if s2 > 0 and h[k] < 1 else float("inf")
            for k in range(n)]
    return {"beta": beta, "leverage": h, "cooks_d": cook, "resid": e, "threshold": 4.0 / n,
            "flagged": [k for k in range(n) if cook[k] > 4.0 / n]}


def jackknife(data, stat, groups=None):
    """Leave-one-out (or leave-one-group-out) values and empirical influence of each unit."""
    f = STATS[stat] if isinstance(stat, str) else stat
    _check(data)
    full = f(data)
    if groups is None:
        units = [[i] for i in range(len(data))]
        labels = list(range(len(data)))
    else:
        if len(groups) != len(data):
            raise ValueError("groups must label every observation")
        labels = list(dict.fromkeys(groups))
        units = [[i for i, g in enumerate(groups) if g == lab] for lab in labels]
    m = len(units)
    if m < 3:
        raise ValueError("need at least 3 units to jackknife")
    loo = []
    for u in units:
        drop = set(u)
        loo.append(f([d for i, d in enumerate(data) if i not in drop]))
    mloo = _mean(loo)
    se = math.sqrt((m - 1) / m * sum((v - mloo) ** 2 for v in loo))
    infl = [(m - 1) * (full - v) for v in loo]
    return {"full": full, "loo": loo, "influence": infl, "labels": labels, "units": units, "se_jack": se}


def lens(data, stat="mean", groups=None, k=5, ks=(1, 5, 10), shrink=0.5):
    """Influence ranking + drop-the-top-k test + ROBUST / LENSED verdict."""
    f = STATS[stat] if isinstance(stat, str) else stat
    jk = jackknife(data, f, groups)
    full = jk["full"]
    sgn = 1.0 if full >= 0 else -1.0
    order = sorted(range(len(jk["labels"])), key=lambda i: -sgn * jk["influence"][i])   # props up the result most
    drops = {}
    for kk in sorted(set(ks) | {k}):
        if kk >= len(order) - 2:
            continue
        gone = set(i for u in order[:kk] for i in jk["units"][u])
        drops[kk] = f([d for i, d in enumerate(data) if i not in gone])
    after = drops.get(k)
    lensed = after is not None and (after * full <= 0 or abs(after) < (1 - shrink) * abs(full))
    top = [{"label": jk["labels"][i], "influence": jk["influence"][i], "loo": jk["loo"][i]} for i in order[:10]]
    return {"stat": full, "se_jack": jk["se_jack"], "drop": drops, "top": top, "k": k,
            "verdict": "LENSED" if lensed else "ROBUST", "n_units": len(order)}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("influence_lens/selftest")
    xs = [rng.gauss(0, 1) for _ in range(60)]
    ys = [0.5 * x + rng.gauss(0, 1) for x in xs]
    clean = ols_influence(xs, ys)
    ok["leverage sums to p (trace of the hat matrix)"] = abs(sum(clean["leverage"]) - 2) < 1e-9
    xs2, ys2 = xs + [8.0], ys + [-10.0]                       # planted high-leverage, off-line point
    oi = ols_influence(xs2, ys2)
    ok["planted high-leverage outlier has the largest Cook's D and is flagged"] = (
        max(range(61), key=lambda i: oi["cooks_d"][i]) == 60 and 60 in oi["flagged"])
    v = [rng.gauss(0, 1) for _ in range(40)]
    jk = jackknife(v, "mean")
    ok["jackknife influence of the mean equals x_i - mean exactly"] = all(
        abs(a - (x - _mean(v))) < 1e-9 for a, x in zip(jk["influence"], v))
    lucky = [rng.gauss(0.0, 0.01) for _ in range(250)]
    for i in (17, 90, 201):
        lucky[i] = 0.15                                        # three huge days carry a zero-edge series
    genuine = [rng.gauss(0.002, 0.01) for _ in range(250)]
    ok["Sharpe carried by 3 planted days is LENSED; genuine drift is ROBUST"] = (
        lens(lucky, "sharpe")["verdict"] == "LENSED" and lens(genuine, "sharpe")["verdict"] == "ROBUST")
    pts = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(50)] + [(9.0, 9.0)]
    lc = lens(pts, "corr", k=1)
    ok["correlation created by one point is LENSED and that point ranks first"] = (
        lc["verdict"] == "LENSED" and lc["top"][0]["label"] == 50)
    assets = [f"A{i % 8}" for i in range(240)]
    rows = [(rng.gauss(0, 1), 0.0) for _ in range(240)]
    rows = [(x, (3.0 * x if a == "A5" else 0.0) + rng.gauss(0, 1)) for (x, _), a in zip(rows, assets)]
    lg = lens(rows, "slope", groups=assets, k=1)
    ok["leave-one-asset-out names the one planted asset (A5) carrying the slope"] = (
        lg["top"][0]["label"] == "A5" and lg["verdict"] == "LENSED")
    try:
        lens([0.1, float("nan"), 0.2, 0.3], "mean")
        ok["planted bad input (NaN) is rejected"] = False
    except ValueError:
        ok["planted bad input (NaN) is rejected"] = True
    for name, val in ok.items():
        print(("PASS " if val else "FAIL ") + name)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    stat = argv[argv.index("--stat") + 1] if "--stat" in argv else "mean"
    rows = []
    with open(argv[0], newline="", encoding="utf-8") as fh:
        for row in csv.reader(fh):
            try:
                rows.append([float(x) for x in row if x.strip() != ""])
            except ValueError:
                continue
    data = [r[0] for r in rows] if stat in ("mean", "sharpe") else [(r[0], r[1]) for r in rows]
    r = lens(data, stat)
    print(f"{stat} = {r['stat']:.6g}  (jackknife SE {r['se_jack']:.3g}, n={r['n_units']})   verdict: {r['verdict']}")
    for kk, v in r["drop"].items():
        print(f"  without top {kk:>2} most supportive points: {v:.6g}")
    print("  most influential rows: " + ", ".join(f"#{t['label']} ({t['influence']:+.3g})" for t in r["top"][:5]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
