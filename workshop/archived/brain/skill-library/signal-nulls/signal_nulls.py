"""signal_nulls - the honest significance toolkit for autocorrelated return series (backs the signal-nulls skill).

Pure stdlib (math, random) so it runs in any project. Provides the concrete HAC-t "judge" that the
self-attacking-referee skill (and its null tournament) says it consumes from here, plus the two shuffle nulls -
the MIS-SPECIFIED naive time-shuffle (shown only to demonstrate the trap) and the CORRECT gross-leg shuffle.

    from signal_nulls import nw_tstat, naive_time_shuffle_tstats, gross_leg_shuffle_means
    t = nw_tstat(strategy_daily_returns)                     # Newey-West HAC t for H0: mean == 0
    python signal_nulls.py --selftest                        # reproduces the trap; checks can fail

Key facts this encodes:
  * Positive serial correlation INFLATES the HAC variance, so the real HAC t is SMALLER than a naive iid t.
  * Permuting the series in time preserves the mean but DESTROYS the autocorrelation, shrinking the variance,
    so the naive-shuffle |t| is LARGER than the real |t| - which is why a time-shuffle is the wrong null.
  * The right null permutes the GROSS input and re-runs the strategy, so the null world keeps the data's
    own autocorrelation and only the timing skill is removed.
"""
from __future__ import annotations

import math
import random


def _auto_lag(n: int) -> int:
    """Newey-West (1994) plug-in truncation lag."""
    if n < 4:
        return 0
    return min(n - 1, int(4 * (n / 100.0) ** (2.0 / 9.0)))


def hac_long_run_var(x: list[float], lag: int | None = None) -> float:
    """Bartlett-kernel HAC estimate of the long-run variance of x (gamma0 + 2 sum (1-k/(L+1)) gamma_k)."""
    n = len(x)
    if n < 2:
        return 0.0
    L = _auto_lag(n) if lag is None else max(0, min(lag, n - 1))
    xbar = sum(x) / n
    d = [v - xbar for v in x]
    gamma0 = sum(v * v for v in d) / n
    lrv = gamma0
    for k in range(1, L + 1):
        w = 1.0 - k / (L + 1.0)            # Bartlett weight (sign here is what the selftest guards)
        gk = sum(d[t] * d[t - k] for t in range(k, n)) / n
        lrv += 2.0 * w * gk
    return lrv


def nw_tstat(x: list[float], lag: int | None = None) -> float:
    """Newey-West HAC t-statistic for H0: mean(x) == 0. This is the significance 'judge' - it already
    accounts for autocorrelation, which is why a time-shuffle null on top of it is double-counting."""
    n = len(x)
    if n < 2:
        return 0.0
    xbar = sum(x) / n
    var_mean = hac_long_run_var(x, lag) / n
    if var_mean <= 0:
        return 0.0
    return xbar / math.sqrt(var_mean)


def naive_time_shuffle_tstats(x: list[float], draws: int = 500, seed: int = 0) -> list[float]:
    """THE TRAP (do not use as a real null). Permute x in time and recompute nw_tstat. The mean is
    unchanged by a permutation but the autocorrelation is destroyed, so these |t| come out INFLATED
    relative to the real nw_tstat whenever x is positively autocorrelated. Returned only to show why."""
    rng = random.Random(seed)
    out = []
    for _ in range(draws):
        y = x[:]
        rng.shuffle(y)
        out.append(nw_tstat(y))
    return out


def gross_leg_shuffle_means(gross: list[float], strategy_fn, draws: int = 500, seed: int = 0) -> list[float]:
    """THE CORRECT null for a timing signal. Permute the GROSS input series, re-run strategy_fn on the
    shuffled input, and collect the strategy's mean return each draw. The null world keeps the data's own
    distribution and removes only the timing skill, so the real strategy mean's rank in this list is honest.
    strategy_fn: list[float] (gross) -> list[float] (strategy returns)."""
    rng = random.Random(seed)
    out = []
    for _ in range(draws):
        g = gross[:]
        rng.shuffle(g)
        r = strategy_fn(g)
        out.append(sum(r) / len(r) if r else 0.0)
    return out


def share_ge(null_values: list[float], real: float) -> float:
    """One-sided empirical p: share of null draws at least as extreme (>=) as the real value."""
    if not null_values:
        return 1.0
    return sum(1 for v in null_values if v >= real) / len(null_values)


def _ar1(n: int, phi: float, drift: float, sd: float, seed: int) -> list[float]:
    rng = random.Random(seed)
    x = []
    prev = 0.0
    for _ in range(n):
        e = rng.gauss(0, sd)
        prev = phi * prev + e
        x.append(drift + prev)
    return x


def _selftest() -> bool:
    ok = {}
    # 1) HAC variance EXCEEDS the iid variance for a positively autocorrelated series (Bartlett sign correct)
    xp = _ar1(4000, phi=0.6, drift=0.0, sd=1.0, seed=1)
    gamma0 = sum((v - sum(xp) / len(xp)) ** 2 for v in xp) / len(xp)
    lrv_pos = hac_long_run_var(xp)
    ok["HAC var > iid var when autocorr is POSITIVE"] = lrv_pos > gamma0 * 1.10
    # 2) ... and is BELOW iid variance for a negatively autocorrelated series (guards a sign/weight bug)
    xn = _ar1(4000, phi=-0.6, drift=0.0, sd=1.0, seed=2)
    gamma0n = sum((v - sum(xn) / len(xn)) ** 2 for v in xn) / len(xn)
    ok["HAC var < iid var when autocorr is NEGATIVE"] = hac_long_run_var(xn) < gamma0n * 0.95
    # 3) THE TRAP reproduced: naive time-shuffle |t| is inflated vs the real HAC |t| on positive-autocorr data
    xd = _ar1(3000, phi=0.6, drift=0.03, sd=1.0, seed=3)
    real_t = abs(nw_tstat(xd))
    shuf = [abs(t) for t in naive_time_shuffle_tstats(xd, draws=300, seed=7)]
    shuf.sort()
    median_shuf = shuf[len(shuf) // 2]
    ok["naive time-shuffle |t| INFLATES above real HAC |t| (the trap)"] = median_shuf > real_t * 1.15
    # 4) the CORRECT gross-leg null: a timing strategy (momentum) has a real edge on autocorrelated data;
    #    shuffling the gross input destroys the autocorrelation, so the null is centered at zero AND the
    #    real strategy's mean sits out in the tail (a valid, honest null that flags the genuine edge).
    def momentum(g):
        return [(1.0 if g[i - 1] > 0 else -1.0) * g[i] for i in range(1, len(g))]
    real_mom = sum(momentum(xd)) / (len(xd) - 1)
    null_means = gross_leg_shuffle_means(xd, strategy_fn=momentum, draws=300, seed=9)
    null_means.sort()
    med_null = null_means[len(null_means) // 2]
    ok["gross-leg null is centered ~0 on shuffled input"] = abs(med_null) < 0.05
    ok["gross-leg null FLAGS the real timing edge (share>=real < 0.10)"] = (
        real_mom > med_null and share_ge(null_means, real_mom) < 0.10)
    # 5) share_ge is a proper fraction and monotone
    ok["share_ge in [0,1] and ordered"] = (share_ge([0, 1, 2], 1.0) == 2 / 3 and share_ge([], 0.0) == 1.0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  (real HAC |t|={real_t:.2f}, median naive-shuffle |t|={median_shuf:.2f}, gross-null median={med_null:.3f})")
    return all(ok.values())


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)
