"""frac_diff - make a price series stationary while keeping as much of its memory as possible (backs the frac-diff skill).

Returns (d = 1) are stationary but throw away the level - the "memory" that a price series carries.
Prices (d = 0) keep it all but are not stationary, so models fit on them are fitting a trend. Fractional
differencing (Lopez de Prado's fixed-width-window FFD) uses a fractional d in between: weights
w_0 = 1, w_k = -w_{k-1} * (d - k + 1) / k, truncated once |w_k| < thresh. min_d() finds the smallest d whose output
passes an ADF stationarity test, and reports how correlated that series still is with the original.

Every output value at t uses inputs at t and earlier only (a fixed backward window) - causal by construction.

    from frac_diff import ffd_weights, frac_diff, adf_t, min_d
    y = frac_diff(log_prices, d=0.4, thresh=1e-4)      # first len(weights)-1 values are None (warm-up)
    min_d(log_prices)   # -> {d, adf_t, crit, corr_with_original, table:[(d, adf_t, corr), ...]}
    python frac_diff.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "adf-test"))

from adf import _t_of                               # noqa: E402  (OLS t-stat of one coefficient)

ADF_CRIT_5PCT = -2.86          # Dickey-Fuller 5% critical value, regression with a constant, large sample


def ffd_weights(d, thresh=1e-4, max_len=10_000):
    if d < 0:
        raise ValueError("d must be >= 0")
    if thresh <= 0:
        raise ValueError("thresh must be > 0")
    w = [1.0]
    k = 1
    while k < max_len:
        nxt = -w[-1] * (d - k + 1) / k
        if abs(nxt) < thresh:
            break
        w.append(nxt)
        k += 1
    return w


def frac_diff(x, d, thresh=1e-4):
    w = ffd_weights(d, thresh)
    L = len(w)
    return [None if t < L - 1 else sum(w[k] * x[t - k] for k in range(L)) for t in range(len(x))]


def adf_t(x, lags=1):
    """ADF t-stat: diff(x)_t = a + b*x_{t-1} + sum c_i*diff(x)_{t-i} + e. More negative = more stationary.
    The regression is adf-test's (adf._t_of); this keeps its own 20-row minimum (adf.adf asks for 20 + k)."""
    x = [v for v in x if v is not None]
    dx = [x[t] - x[t - 1] for t in range(1, len(x))]
    rows, y = [], []
    for t in range(lags, len(dx)):
        rows.append([1.0, x[t]] + [dx[t - i] for i in range(1, lags + 1)])
        y.append(dx[t])
    if len(y) < 20:
        raise ValueError("series too short for an ADF test after warm-up")
    return _t_of(rows, y, 1)


def _corr(a, b):
    pairs = [(p, q) for p, q in zip(a, b) if p is not None and q is not None]
    n = len(pairs)
    ma, mb = sum(p for p, _ in pairs) / n, sum(q for _, q in pairs) / n
    sab = sum((p - ma) * (q - mb) for p, q in pairs)
    sa = math.sqrt(sum((p - ma) ** 2 for p, _ in pairs))
    sb = math.sqrt(sum((q - mb) ** 2 for _, q in pairs))
    return sab / (sa * sb) if sa > 0 and sb > 0 else float("nan")


def min_d(x, step=0.1, thresh=1e-4, crit=ADF_CRIT_5PCT):
    """Smallest d on a grid of `step` whose FFD series passes ADF at `crit`. d is None if even d=1 fails."""
    table, found = [], None
    steps = int(round(1 / step))
    for i in range(steps + 1):
        d = round(i * step, 10)
        y = frac_diff(x, d, thresh)
        t = adf_t(y)
        table.append((d, t, _corr(x, y)))
        if found is None and t < crit:
            found = (d, t, table[-1][2])
    return {"d": found[0] if found else None, "adf_t": found[1] if found else None, "crit": crit,
            "corr_with_original": found[2] if found else None,
            "level_weight": level_weight(found[0], thresh) if found else None, "table": table}


def level_weight(d, thresh=1e-4):
    """Sum of the truncated FFD weights = the share of the raw LEVEL still inside the output. For a true unit-root
    series any value > 0 means the output still contains a random walk, however the ADF test came out."""
    return sum(ffd_weights(d, thresh))


def _selftest() -> bool:
    ok = {}
    rng = random.Random(9)
    x = [0.0]
    for _ in range(1500):
        x.append(x[-1] + rng.gauss(0, 1))
    ok["d = 0 returns the series itself"] = frac_diff(x, 0) == x
    y1 = frac_diff(x, 1.0)
    ok["d = 1 is the first difference"] = all(abs(y1[t] - (x[t] - x[t - 1])) < 1e-12 for t in range(1, len(x)))
    w = ffd_weights(0.5, 1e-9)[:5]
    closed = [1.0, -0.5, -0.125, -0.0625, -0.0390625]               # (-1)^k * C(0.5, k)
    ok["weights match the binomial series at d = 0.5"] = all(abs(a - b) < 1e-15 for a, b in zip(w, closed))
    ok["a random walk fails ADF at d = 0 and passes at d = 1"] = adf_t(x) > ADF_CRIT_5PCT and adf_t(y1) < ADF_CRIT_5PCT
    res = min_d(x)
    tab = {round(d, 1): (t, c) for d, t, c in res["table"]}
    below = round(res["d"] - 0.1, 1) if res["d"] else None
    ok["min d passes ADF, the grid step below it fails, and d < 1"] = (res["d"] is not None and res["d"] < 1
                                                                     and tab[below][0] >= ADF_CRIT_5PCT)
    ok["min-d series keeps more memory than returns (corr higher than at d = 1)"] = res["corr_with_original"] > tab[1.0][1]
    ok["level weight is 1 at d = 0, ~0 at d = 1, and falls as d rises"] = (abs(level_weight(0) - 1) < 1e-12 and
        abs(level_weight(1.0)) < 1e-12 and level_weight(0.2) > level_weight(0.5) > level_weight(0.8))
    z = x[:900] +[v * 5 + 100 for v in x[900:]]                    # rewrite the future after bar 899
    a, b = frac_diff(x, 0.4), frac_diff(z, 0.4)
    ok["output at t ignores everything after t (causal)"] = a[899] == b[899]
    try:
        frac_diff(x, -0.3)
        ok["planted bad input (negative d) is rejected"] = False
    except ValueError:
        ok["planted bad input (negative d) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  random walk, 1500 bars: min d = {res['d']} (ADF {res['adf_t']:.2f} vs {ADF_CRIT_5PCT}), "
          f"corr with original {res['corr_with_original']:.2f} vs {tab[1.0][1]:.2f} for plain differences; "
          f"window length at that d = {len(ffd_weights(res['d']))}; level weight {res['level_weight']:.2f} "
          "(> 0: on a pure random walk the ADF pass is low power, not true stationarity)")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
