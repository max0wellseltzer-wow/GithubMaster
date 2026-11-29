"""mc_paths.py - bootstrap equity paths from a return series (pure stdlib).

Resample simple returns (iid or circular moving-block) into many equity paths
and report the distribution of terminal wealth, max drawdown, probability of
ruin (wealth ever <= ruin level) and time-to-recover from each path's max
drawdown. Seeded RNG; paths are generated one at a time (low RAM).

Usage:
    python mc_paths.py --selftest
    python mc_paths.py returns.txt --paths 2000 --horizon 252 --method block --block 20 --ruin 0.5 --seed 0
    (returns.txt: one simple return per line, or CSV whose last column is the return)

    from mc_paths import simulate
    simulate(returns, n_paths=2000, horizon=252, method="block", block=20, ruin=0.5, seed=0)
"""
import json
import math
import random
import sys

PCTS = (5, 25, 50, 75, 95)


def _check(returns):
    if not isinstance(returns, (list, tuple)) or len(returns) == 0:
        raise ValueError("returns must be a non-empty list")
    for x in returns:
        if not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError("returns must be finite numbers, got %r" % (x,))
        if x <= -1.0:
            raise ValueError("a simple return <= -100%% (%r) wipes out the path; check units" % (x,))


def percentile(sorted_xs, q):
    """Linear-interpolated percentile of an ascending list, q in [0, 100]."""
    if not sorted_xs:
        return None
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = (len(sorted_xs) - 1) * q / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def resample(returns, horizon, method="iid", block=20, rng=None):
    """One bootstrapped return sequence of length `horizon`."""
    rng = rng or random.Random(0)
    n = len(returns)
    if method == "iid":
        return [returns[rng.randrange(n)] for _ in range(horizon)]
    if method == "block":
        if block < 1:
            raise ValueError("block must be >= 1")
        out = []
        while len(out) < horizon:
            s = rng.randrange(n)
            for k in range(block):
                out.append(returns[(s + k) % n])   # circular blocks
                if len(out) == horizon:
                    break
        return out
    raise ValueError("method must be 'iid' or 'block'")


def path_stats(rets, start=1.0, ruin_level=None):
    """Walk one path. Returns terminal, max drawdown (fraction), ruined flag,
    recovery bars of the max drawdown (None if never recovered, 0 if no drawdown)."""
    w = peak = start
    peak_i = 0
    mdd, mdd_peak_val, mdd_trough_i = 0.0, start, 0
    ruined = ruin_level is not None and start <= ruin_level
    eq = [start]
    for i, r in enumerate(rets, 1):
        w *= (1.0 + r)
        eq.append(w)
        if ruin_level is not None and w <= ruin_level:
            ruined = True
        if w > peak:
            peak, peak_i = w, i
        dd = 1.0 - w / peak
        if dd > mdd:
            mdd, mdd_peak_val, mdd_trough_i = dd, peak, i
    recover = 0
    if mdd > 0:
        recover = None
        for j in range(mdd_trough_i + 1, len(eq)):
            if eq[j] >= mdd_peak_val:
                recover = j - mdd_trough_i
                break
    return {"terminal": w, "max_drawdown": mdd, "ruined": ruined, "recover_bars": recover}


def _dist(xs):
    s = sorted(xs)
    return {"p%d" % q: percentile(s, q) for q in PCTS} if s else None


def simulate(returns, n_paths=1000, horizon=None, method="iid", block=20,
             ruin=0.5, start=1.0, seed=0):
    """ruin: wealth level as a fraction of start (0.5 = lost half). None to skip."""
    _check(returns)
    if n_paths < 1:
        raise ValueError("n_paths must be >= 1")
    horizon = len(returns) if horizon is None else int(horizon)
    if horizon < 1:
        raise ValueError("horizon must be >= 1")
    rng = random.Random(seed)
    lvl = None if ruin is None else ruin * start
    term, mdd, rec = [], [], []
    ruined = unrecovered = 0
    for _ in range(n_paths):
        st = path_stats(resample(returns, horizon, method, block, rng), start, lvl)
        term.append(st["terminal"])
        mdd.append(st["max_drawdown"])
        ruined += st["ruined"]
        if st["recover_bars"] is None:
            unrecovered += 1
        else:
            rec.append(st["recover_bars"])
    return {
        "n_paths": n_paths, "horizon": horizon, "method": method,
        "block": block if method == "block" else None, "seed": seed,
        "terminal_wealth": _dist(term),
        "mean_terminal": sum(term) / n_paths,
        "prob_loss": sum(1 for t in term if t < start) / n_paths,
        "max_drawdown": _dist(mdd),
        "ruin_level": ruin, "prob_ruin": (ruined / n_paths) if lvl is not None else None,
        "recover_bars_recovered_paths": _dist(rec),
        "share_never_recovered": unrecovered / n_paths,
    }


def lag1_autocorr(xs):
    n = len(xs)
    m = sum(xs) / n
    den = sum((x - m) ** 2 for x in xs)
    if den == 0:
        return 0.0
    return sum((xs[i] - m) * (xs[i - 1] - m) for i in range(1, n)) / den


def _selftest():
    ok_all = True

    def check(name, cond, detail=""):
        nonlocal ok_all
        print(("PASS " if cond else "FAIL ") + name + (("  " + detail) if detail else ""))
        ok_all = ok_all and bool(cond)

    const = [0.001] * 50
    a = simulate(const, n_paths=50, horizon=100, method="iid", seed=1)
    b = simulate(const, n_paths=50, horizon=100, method="block", block=7, seed=2)
    exact = 1.001 ** 100
    det = all(abs(v - exact) < 1e-12 for d in (a, b) for v in d["terminal_wealth"].values()) \
        and a["max_drawdown"]["p95"] == 0.0 and a["prob_ruin"] == 0.0
    check("zero_variance_gives_deterministic_path", det,
          "terminal %.6f for every path, mdd 0" % exact)

    rng = random.Random(11)
    low = [rng.gauss(0.0003, 0.01) for _ in range(1000)]
    high = [max(-0.95, rng.gauss(0.0003, 0.04)) for _ in range(1000)]
    rl = simulate(low, 1000, 252, ruin=0.7, seed=3)
    rh = simulate(high, 1000, 252, ruin=0.7, seed=3)
    check("ruin_higher_for_higher_vol", rh["prob_ruin"] > rl["prob_ruin"] + 0.1,
          "P(ruin<0.7): sd1%% %.3f vs sd4%% %.3f" % (rl["prob_ruin"], rh["prob_ruin"]))

    rng = random.Random(21)
    phi, ar, x = 0.6, [], 0.0
    for _ in range(2000):
        x = phi * x + rng.gauss(0, 0.01)
        ar.append(x)
    true_ac = lag1_autocorr(ar)
    r2 = random.Random(4)
    ac_iid = sum(lag1_autocorr(resample(ar, 2000, "iid", rng=r2)) for _ in range(20)) / 20
    ac_blk = sum(lag1_autocorr(resample(ar, 2000, "block", 25, rng=r2)) for _ in range(20)) / 20
    check("block_preserves_ar1_autocorr_better_than_iid",
          abs(ac_blk - true_ac) < abs(ac_iid - true_ac) and abs(ac_blk - true_ac) < 0.1,
          "lag-1 ac: series %.3f, block %.3f, iid %.3f" % (true_ac, ac_blk, ac_iid))

    rm = simulate(low, 500, 252, method="block", block=10, seed=5)
    mono = True
    for key in ("terminal_wealth", "max_drawdown", "recover_bars_recovered_paths"):
        d = rm[key]
        vals = [d["p%d" % q] for q in PCTS]
        mono = mono and all(vals[i] <= vals[i + 1] for i in range(len(vals) - 1))
    check("percentiles_monotone", mono,
          "terminal p5..p95 [%s]" % ", ".join("%.3f" % rm["terminal_wealth"]["p%d" % q] for q in PCTS))

    raised = 0
    for bad in ([], [0.01, float("inf")], [0.02, -1.0]):
        try:
            simulate(bad, 10, 10)
        except ValueError:
            raised += 1
    check("planted_bad_input_raises", raised == 3, "%d/3 raised (empty, inf, -100%%)" % raised)

    s1 = simulate(low, 200, 100, seed=9)
    s2 = simulate(low, 200, 100, seed=9)
    s3 = simulate(low, 200, 100, seed=10)
    check("seeded_reproducible", s1 == s2 and s1 != s3)

    ps = path_stats([0.2, -0.5, 1.1666666666666667], 1.0)
    check("known_path_drawdown_and_recovery",
          abs(ps["max_drawdown"] - 0.5) < 1e-12 and ps["recover_bars"] == 1
          and path_stats([0.1, -0.5], 1.0)["recover_bars"] is None,
          "1 -> 1.2 -> 0.6 -> 1.4: mdd %.3f, recovered in %s bar" % (ps["max_drawdown"], ps["recover_bars"]))

    return ok_all


def _load(path):
    xs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                xs.append(float(line.split(",")[-1]))
            except ValueError:
                continue
    return xs


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    p = argparse.ArgumentParser(description="bootstrap equity paths")
    p.add_argument("file")
    p.add_argument("--paths", type=int, default=1000)
    p.add_argument("--horizon", type=int, default=None)
    p.add_argument("--method", choices=["iid", "block"], default="block")
    p.add_argument("--block", type=int, default=20)
    p.add_argument("--ruin", type=float, default=0.5)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    print(json.dumps(simulate(_load(a.file), a.paths, a.horizon, a.method, a.block,
                              a.ruin, 1.0, a.seed), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
