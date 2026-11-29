"""First step: measure how often tv-lens's surprise scan flags a cell when NOTHING is going on.

The scan (tv-lens/lens/scan/surprises.py) claims: own-history tails expected = cells * 2*tail_pct/100
(2% at the default tail_pct=1). The xs side prints no expected count. This script runs a byte-identical copy of
lens/features/norms.py own_percentile and robust_z (copied, not imported, so nothing is written under
C:\\Autotrade) on no-signal synthetic worlds and counts flags. Seeded; stdlib + numpy only.
"""
from __future__ import annotations

import math
import sys

import numpy as np

# ---- verbatim logic from C:\Autotrade\tv-lens\lens\features\norms.py (statuses replaced by strings) ----
def own_percentile(series, max_bars, min_obs):
    if not len(series) or not np.isfinite(series[-1]):
        return None, "NA"
    hist = series[np.isfinite(series)][-max_bars:]
    if len(hist) < min_obs:
        return None, "NEH"
    cur = series[-1]
    return float((np.sum(hist < cur) + 0.5 * np.sum(hist == cur)) / len(hist) * 100.0), "OK"


def robust_z(values, liquid, min_n=10):
    pool = np.array([values[k] for k in liquid if k in values], dtype=float)
    if len(pool) < min_n:
        return {}, "NEH"
    med = float(np.median(pool))
    mad = float(np.median(np.abs(pool - med))) * 1.4826
    if mad <= 0:
        return {}, "DEG"
    return {k: (v - med) / mad for k, v in values.items()}, "OK"
# ---------------------------------------------------------------------------------------------------------

TAIL = 1.0        # lens.toml [surprises] tail_pct
XZ = 3.0          # lens.toml [surprises] xs_abs_z
MAXB = 730        # lens.toml own_history_max_bars
MINOBS = 100      # lens.toml own_history_min_obs


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def rolling_std(r, w):
    c1 = np.concatenate([[0], np.cumsum(r)])
    c2 = np.concatenate([[0], np.cumsum(r * r)])
    s1 = c1[w:] - c1[:-w]
    s2 = c2[w:] - c2[:-w]
    return np.sqrt(np.maximum(s2 / w - (s1 / w) ** 2, 0))


def rolling_sum(r, w):
    c = np.concatenate([[0], np.cumsum(r)])
    return c[w:] - c[:-w]


def garch_returns(rng, n, omega=0.05, a=0.08, b=0.9):
    e = rng.standard_normal(n)
    r = np.empty(n)
    h = omega / (1 - a - b)
    for t in range(n):
        r[t] = math.sqrt(h) * e[t]
        h = omega + a * r[t] ** 2 + b * h
    return r


def ar1(rng, n, phi):
    e = rng.standard_normal(n)
    x = np.empty(n)
    x[0] = e[0] / math.sqrt(1 - phi * phi)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + e[t]
    return x


# Each world returns a stationary, no-signal feature series of length L (the last value is "today").
WORLDS = {
    "iid normal value":            lambda rng, L: rng.standard_normal(L),
    "1-bar return, t(3)":          lambda rng, L: rng.standard_t(3, L),
    "AR(1) phi 0.9":               lambda rng, L: ar1(rng, L + 500, 0.9)[-L:],
    "AR(1) phi 0.99":              lambda rng, L: ar1(rng, L + 3000, 0.99)[-L:],
    "20-bar return (overlap)":     lambda rng, L: rolling_sum(rng.standard_normal(L + 19), 20),
    "20-bar vol, iid normal ret":  lambda rng, L: rolling_std(rng.standard_normal(L + 19), 20),
    "20-bar vol, GARCH ret":       lambda rng, L: rolling_std(garch_returns(rng, L + 2019)[-(L + 19):], 20),
    "60-bar vol, GARCH ret":       lambda rng, L: rolling_std(garch_returns(rng, L + 2059)[-(L + 59):], 60),
}


def own_side(trials, L, seed):
    print(f"\nOWN-HISTORY side: history length {L} bars, tail_pct {TAIL:g} -> claimed rate {2 * TAIL:.2f}%, "
          f"{trials} independent no-signal series per world (seed {seed})")
    print(f"{'world':30s} {'flag rate':>9s} {'Wilson 95%':>17s} {'x claim':>8s}  low/high")
    out = {}
    for wi, (name, gen) in enumerate(WORLDS.items()):
        rng = np.random.default_rng(seed + 1000 * wi)
        lo = hi = 0
        for _ in range(trials):
            p, s = own_percentile(gen(rng, L), MAXB, MINOBS)
            assert s == "OK"
            lo += p <= TAIL
            hi += p >= 100 - TAIL
        k = lo + hi
        a, b = wilson(k, trials)
        rate = k / trials
        out[name] = rate
        print(f"{name:30s} {100 * rate:8.2f}% [{100 * a:5.2f}%,{100 * b:5.2f}%] {rate / (2 * TAIL / 100):7.2f}x  {lo}/{hi}")
    return out


def xs_side(trials, N, seed):
    print(f"\nCROSS-SECTION side: {N} instruments, |xz| >= {XZ:g}; the scan prints NO expected count for this side. "
          f"Normal-theory rate would be {200 * (1 - 0.5 * (1 + math.erf(XZ / math.sqrt(2)))):.2f}% ({trials} days)")
    for name, draw in {"normal values": lambda rng: rng.standard_normal(N),
                       "t(3) values": lambda rng: rng.standard_t(3, N),
                       "lognormal (vol-like) values": lambda rng: np.exp(0.5 * rng.standard_normal(N))}.items():
        rng = np.random.default_rng(seed)
        k = n = 0
        for _ in range(trials):
            v = draw(rng)
            vals = {str(i): float(x) for i, x in enumerate(v)}
            z, s = robust_z(vals, list(vals))
            if s != "OK":
                continue
            n += N
            k += sum(abs(x) >= XZ for x in z.values())
        a, b = wilson(k, n)
        print(f"{name:30s} {100 * k / n:8.2f}% [{100 * a:5.2f}%,{100 * b:5.2f}%]")


def overdispersion(days, n_inst, n_feat, rho, seed):
    """The excess z assumes cells are independent. Give every instrument a common market factor (corr rho) and
    let the features be overlapping 5/10/20/40-bar returns, then see how wide the 'excess z' really is under the null."""
    print(f"\nEXCESS-Z width: {n_inst} instruments x {n_feat} overlapping-return features, market corr {rho}, {days} "
          f"null days (seed {seed}). An honest z has sd 1 and |z|>2 about 4.6% of days.")
    rng = np.random.default_rng(seed)
    L = MAXB + 40
    wins = [5, 10, 20, 40][:n_feat]
    zs = []
    for _ in range(days):
        m = rng.standard_normal(L + 40)
        own = 0
        for _i in range(n_inst):
            r = math.sqrt(rho) * m + math.sqrt(1 - rho) * rng.standard_normal(L + 40)
            for w in wins:
                p, _s = own_percentile(rolling_sum(r, w)[-MAXB:], MAXB, MINOBS)
                own += p <= TAIL or p >= 100 - TAIL
        n = n_inst * len(wins)
        q = 2 * TAIL / 100
        exp = n * q
        zs.append((own - exp) / math.sqrt(exp * (1 - q)))
    zs = np.array(zs)
    print(f"  sd of excess z {zs.std():.2f}   share of null days with |z|>2: {100 * np.mean(np.abs(zs) > 2):.1f}%   "
          f"max z {zs.max():.1f}")


if __name__ == "__main__":
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    own_side(trials, MAXB, 20261018)
    own_side(trials, MINOBS, 20261019)
    xs_side(2000, 40, 7)
    overdispersion(400, 40, 4, 0.5, 11)
