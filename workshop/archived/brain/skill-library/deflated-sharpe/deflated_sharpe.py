"""deflated_sharpe - is this Sharpe ratio still impressive after you count how many strategies you tried?

Try enough strategies and the best one will show a great Sharpe by pure luck. Bailey & Lopez de Prado's
Probabilistic Sharpe Ratio (PSR) gives the probability that the TRUE Sharpe exceeds a benchmark, correcting for
sample length, skew and fat tails. The Deflated Sharpe Ratio (DSR) sets that benchmark to the Sharpe you'd
EXPECT from the best of N noise strategies (it grows with N and with how spread out the trials' Sharpes were) -
so DSR is "the probability this is skill, given everything you tried". DSR > 0.95 is the usual bar. Sharpes here
are per-period (not annualized) to match n. Pure stdlib (statistics.NormalDist).

    from deflated_sharpe import moments, psr, expected_max_sharpe, deflated_sharpe, break_even_trials
    deflated_sharpe(best_strategy_returns, trial_sharpes)    # -> {sharpe, dsr, sr0, n_trials}
    break_even_trials(sharpe, n_obs)                         # inverse: most trials this Sharpe survives
    python deflated_sharpe.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from statistics import NormalDist

N01 = NormalDist()
EULER_GAMMA = 0.5772156649015329


def moments(returns) -> dict:
    """Per-period Sharpe (mean/stdev), skewness, and (non-excess) kurtosis of a return series."""
    n = len(returns)
    if n < 3:
        raise ValueError("need at least 3 returns")
    m = sum(returns) / n
    var = sum((r - m) ** 2 for r in returns) / n
    sd = math.sqrt(var)
    if sd == 0:
        raise ValueError("returns have zero variance")
    skew = sum((r - m) ** 3 for r in returns) / n / sd ** 3
    kurt = sum((r - m) ** 4 for r in returns) / n / sd ** 4
    return {"n": n, "sharpe": m / sd, "skew": skew, "kurt": kurt}


def psr(sr: float, sr_star: float, n: int, skew: float = 0.0, kurt: float = 3.0) -> float:
    """P(true Sharpe > sr_star), correcting for sample length n, skew and kurtosis (normal: skew 0, kurt 3)."""
    denom = 1 - skew * sr + (kurt - 1) / 4 * sr * sr
    if n < 2 or denom <= 0:
        raise ValueError("need n >= 2 and a valid moment correction")
    return N01.cdf((sr - sr_star) * math.sqrt(n - 1) / math.sqrt(denom))


def expected_max_sharpe(trial_sharpes) -> float:
    """Sharpe expected from the best of N skill-less trials with the observed spread of trial Sharpes."""
    n = len(trial_sharpes)
    if n < 2:
        return 0.0
    mu = sum(trial_sharpes) / n
    var = sum((s - mu) ** 2 for s in trial_sharpes) / (n - 1)
    a = N01.inv_cdf(1 - 1 / n)
    b = N01.inv_cdf(1 - 1 / (n * math.e))
    return math.sqrt(var) * ((1 - EULER_GAMMA) * a + EULER_GAMMA * b)


def deflated_sharpe(best_returns, trial_sharpes) -> dict:
    mo = moments(best_returns)
    sr0 = expected_max_sharpe(trial_sharpes)
    return {"sharpe": round(mo["sharpe"], 5), "sr0": round(sr0, 5), "n_trials": len(trial_sharpes),
            "psr_vs_zero": round(psr(mo["sharpe"], 0.0, mo["n"], mo["skew"], mo["kurt"]), 4),
            "dsr": round(psr(mo["sharpe"], sr0, mo["n"], mo["skew"], mo["kurt"]), 4)}


def _sr0_for(n_trials: int, var_trials: float) -> float:
    """expected_max_sharpe's formula for N trials with a given cross-trial Sharpe variance (0 for N < 2)."""
    if n_trials < 2:
        return 0.0
    a = N01.inv_cdf(1 - 1 / n_trials)
    b = N01.inv_cdf(1 - 1 / (n_trials * math.e))
    return math.sqrt(var_trials) * ((1 - EULER_GAMMA) * a + EULER_GAMMA * b)


def break_even_trials(sharpe: float, n_obs: int, skew: float = 0.0, kurt: float = 3.0, var_trials: float = None,
                      target: float = 0.95, max_trials: int = 10 ** 9) -> int:
    """INVERSE of deflated_sharpe: the largest number of independent trials N for which this per-period Sharpe's
    DSR still reaches `target` - "you could have tried at most N things for this to still be real".
    var_trials is the variance of Sharpe across the trials; default 1/n_obs (skill-less trials of this length).
    Returns 0 when even a single trial falls short, max_trials when it never falls short within the cap."""
    if n_obs < 2 or not 0 < target < 1:
        raise ValueError("need n_obs >= 2 and 0 < target < 1")
    v = 1.0 / n_obs if var_trials is None else var_trials
    if v < 0:
        raise ValueError("var_trials must be >= 0")

    def ok(n):
        return psr(sharpe, _sr0_for(n, v), n_obs, skew, kurt) >= target
    if not ok(1):
        return 0
    if ok(max_trials):
        return max_trials
    lo, hi = 1, max_trials                       # DSR falls as N grows: ok(lo) holds, ok(hi) fails
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


def _selftest() -> bool:
    ok = {}
    rng = random.Random(11)
    T, N = 250, 100
    trials = [[rng.gauss(0, 0.01) for _ in range(T)] for _ in range(N)]     # 100 skill-less strategies
    sharpes = [moments(t)["sharpe"] for t in trials]
    best = trials[max(range(N), key=lambda i: sharpes[i])]
    d = deflated_sharpe(best, sharpes)
    ok["the luckiest of 100 noise strategies looks good undeflated (PSR vs 0 > 0.95)"] = (d["psr_vs_zero"] > 0.95)
    ok["...but its DEFLATED Sharpe is not significant (DSR < 0.95)"] = (d["dsr"] < 0.95)
    real = [rng.gauss(0.003, 0.01) for _ in range(T)]                       # a genuine edge (SR ~0.3/period)
    dr = deflated_sharpe(real, sharpes + [moments(real)["sharpe"]])
    ok["a genuinely strong strategy survives deflation (DSR > 0.95)"] = (dr["dsr"] > 0.95)
    ok["the expected max Sharpe grows with the number of trials"] = (
        expected_max_sharpe(sharpes[:10]) < expected_max_sharpe(sharpes))
    ok["fat tails lower PSR (kurtosis 9 vs 3)"] = (psr(0.1, 0, 250, 0, 9) < psr(0.1, 0, 250, 0, 3))
    ok["more data raises PSR for the same Sharpe"] = (psr(0.1, 0, 1000) > psr(0.1, 0, 100))
    bad = False
    try:
        moments([0.01, 0.01, 0.01])
    except ValueError:
        bad = True
    ok["a zero-variance series is rejected"] = bad
    nb = break_even_trials(0.2, 250)
    ok["break_even_trials: DSR passes at N, fails at N+1; a weaker Sharpe affords fewer trials"] = (
        1 < nb < 10 ** 9 and psr(0.2, _sr0_for(nb, 1 / 250), 250) >= 0.95
        and psr(0.2, _sr0_for(nb + 1, 1 / 250), 250) < 0.95 and break_even_trials(0.15, 250) < nb
        and break_even_trials(0.05, 250) == 0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  luckiest-of-100: SR={d['sharpe']} PSR={d['psr_vs_zero']} but DSR={d['dsr']} (SR0={d['sr0']}); real edge DSR={dr['dsr']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
