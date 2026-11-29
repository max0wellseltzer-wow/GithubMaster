"""copula_dep - dependence beyond linear correlation for two return series (backs copula-dependence).

Pearson correlation is one number for the whole joint distribution and it is fooled by outliers and by any
nonlinear-but-monotone relationship. This tool reports:
  * Pearson vs Spearman (rank) vs Kendall tau-b (O(n log n), ties handled);
  * empirical lower / upper tail dependence: P(Y in its bottom q | X in its bottom q) and the top-q analogue,
    for several q, plus the ratio to q (ratio ~1 = independent tails);
  * what a Gaussian copula with the SAME rank correlation (rho = sin(pi*tau/2)) would imply for those tail
    probabilities - simulated, seeded - so "the tails are fatter than a normal model says" is a number;
  * a crash-correlation report: Pearson correlation inside the days where EITHER series is in its worst decile,
    next to the same quantity under the Gaussian copula with the data's own margins (conditioning on bad days
    changes correlation by itself, so the raw crash number needs that baseline).
Paper-only research. In-sample description, not a forecast. Pure stdlib.

    from copula_dep import analyze
    analyze(x, y, qs=(0.01, 0.025, 0.05, 0.10), n_sim=200000, seed=0)
    python copula_dep.py --selftest
    python copula_dep.py data.csv [--cols a,b] [--q 0.01,0.05,0.1] [--sims 200000] [--seed 0]
"""
from __future__ import annotations

import csv
import json
import math
import random
import sys
from pathlib import Path
from statistics import NormalDist

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "rank-stats"))

from rank_stats import kendall_tau_b as _kendall_tau_b  # noqa: E402
from rank_stats import rank as ranks                # noqa: E402  (1-based ranks; ties share their average rank)

_N = NormalDist()
MIN_N = 30


# ---------------------------------------------------------------- validation + basic stats
def _check(x, y, min_n=MIN_N):
    if len(x) != len(y):
        raise ValueError(f"length mismatch: {len(x)} vs {len(y)}")
    if len(x) < min_n:
        raise ValueError(f"too short: n={len(x)} < {min_n}")
    xs, ys = [float(v) for v in x], [float(v) for v in y]
    for v in xs + ys:
        if not math.isfinite(v):
            raise ValueError("non-finite value in input")
    return xs, ys


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 0 or syy <= 0:
        raise ValueError("zero-variance series")
    return sxy / math.sqrt(sxx * syy)


def spearman(x, y):
    return pearson(ranks(x), ranks(y))


def kendall_tau(x, y):
    """Kendall tau-b by Knight's O(n log n) merge-sort algorithm (ties in x, y and joint ties handled), from
    the shared rank-stats skill. Raises ValueError where rank-stats returns None (constant series, n < 2)."""
    tau = _kendall_tau_b(x, y)
    if tau is None:
        raise ValueError("a series is constant; tau undefined")
    return tau


def kendall_brute(x, y):
    """O(n^2) reference tau-b, for checking."""
    n, s, tx, ty = len(x), 0, 0, 0
    for i in range(n):
        for j in range(i + 1, n):
            dx, dy = x[i] - x[j], y[i] - y[j]
            if dx == 0:
                tx += 1
            if dy == 0:
                ty += 1
            s += (dx > 0) - (dx < 0) if dy > 0 else ((dx < 0) - (dx > 0) if dy < 0 else 0)
    n0 = n * (n - 1) // 2
    return s / math.sqrt((n0 - tx) * (n0 - ty))


# ---------------------------------------------------------------- tails
def tail_dependence(x, y, qs):
    """Empirical conditional tail probabilities from ranks. lower(q) = P(Ry<=qn | Rx<=qn); upper analogous."""
    n = len(x)
    rx, ry = ranks(x), ranks(y)
    out = []
    for q in qs:
        k = q * n
        nl_x = sum(1 for a in rx if a <= k)
        nu_x = sum(1 for a in rx if a > n - k)
        lo = sum(1 for a, b in zip(rx, ry) if a <= k and b <= k)
        up = sum(1 for a, b in zip(rx, ry) if a > n - k and b > n - k)
        lo_p = lo / nl_x if nl_x else float("nan")
        up_p = up / nu_x if nu_x else float("nan")
        out.append({"q": q, "n_tail": nl_x, "lower": lo_p, "upper": up_p,
                    "lower_ratio": lo_p / q, "upper_ratio": up_p / q})
    return out


def _gauss_pairs(rho, n_sim, seed):
    rng = random.Random(f"copula_dep/{seed}")   # namespaced so it never replays a caller's Random(seed) stream
    c = math.sqrt(max(1.0 - rho * rho, 0.0))
    for _ in range(n_sim):
        z1 = rng.gauss(0.0, 1.0)
        yield z1, rho * z1 + c * rng.gauss(0.0, 1.0)


def gaussian_tail_sim(rho, qs, n_sim=200000, seed=0):
    """Simulated Gaussian-copula conditional tail prob for each q (both tails pooled - they are equal)."""
    zs = [(q, _N.inv_cdf(q)) for q in qs]
    cnt = [0] * len(qs)
    for z1, z2 in _gauss_pairs(rho, n_sim, seed):
        for i, (q, zq) in enumerate(zs):
            if z1 <= zq and z2 <= zq:
                cnt[i] += 1
            if z1 >= -zq and z2 >= -zq:
                cnt[i] += 1
    return {q: cnt[i] / (2.0 * n_sim * q) for i, q in enumerate(qs)}


def gaussian_tail_exact(rho, q, steps=4000):
    """P(Z2<=zq | Z1<=zq) for a bivariate normal by Simpson quadrature (cross-check for the simulation)."""
    h = _N.inv_cdf(q)
    c = math.sqrt(max(1.0 - rho * rho, 1e-300))
    a, b = -9.0, h
    if steps % 2:
        steps += 1
    dz = (b - a) / steps
    tot = 0.0
    for i in range(steps + 1):
        z = a + i * dz
        f = _N.pdf(z) * _N.cdf((h - rho * z) / c)
        tot += f * (1 if i in (0, steps) else (4 if i % 2 else 2))
    return tot * dz / 3.0 / q


# ---------------------------------------------------------------- crash correlation
def crash_corr(x, y, frac=0.10):
    """Pearson inside days where either series is in its worst `frac` (by rank), plus the complement."""
    n = len(x)
    rx, ry = ranks(x), ranks(y)
    k = frac * n
    bad = [i for i in range(n) if rx[i] <= k or ry[i] <= k]
    calm = [i for i in range(n) if not (rx[i] <= k or ry[i] <= k)]
    def sub(idx):
        if len(idx) < 3:
            return float("nan")
        try:
            return pearson([x[i] for i in idx], [y[i] for i in idx])
        except ValueError:
            return float("nan")
    return {"frac": frac, "n_crash_days": len(bad), "crash_corr": sub(bad), "calm_corr": sub(calm)}


def gaussian_crash_corr(x, y, rho, frac=0.10, n_sim=20000, seed=0):
    """Crash correlation under a Gaussian copula with rank-matched rho and the data's OWN margins."""
    sx, sy = sorted(x), sorted(y)
    n = len(x)
    gx, gy = [], []
    for z1, z2 in _gauss_pairs(rho, n_sim, seed + 7919):
        gx.append(sx[min(int(_N.cdf(z1) * n), n - 1)])
        gy.append(sy[min(int(_N.cdf(z2) * n), n - 1)])
    return crash_corr(gx, gy, frac)


# ---------------------------------------------------------------- top level
def analyze(x, y, qs=(0.01, 0.025, 0.05, 0.10), n_sim=200000, crash_frac=0.10, seed=0):
    x, y = _check(x, y)
    tau = kendall_tau(x, y)
    rho_g = math.sin(math.pi * tau / 2.0)
    tails = tail_dependence(x, y, qs)
    gtail = gaussian_tail_sim(rho_g, qs, n_sim, seed)
    for row in tails:
        g = gtail[row["q"]]
        row["gaussian"] = g
        row["lower_vs_gaussian"] = row["lower"] / g if g > 0 else float("inf")
        row["upper_vs_gaussian"] = row["upper"] / g if g > 0 else float("inf")
        if row["q"] * len(x) < 20:
            row["warning"] = "fewer than 20 tail days - very noisy"
    cc = crash_corr(x, y, crash_frac)
    gcc = gaussian_crash_corr(x, y, rho_g, crash_frac, max(20000, len(x)), seed)
    cc["gaussian_crash_corr"] = gcc["crash_corr"]
    cc["gaussian_calm_corr"] = gcc["calm_corr"]
    return {"n": len(x), "pearson": pearson(x, y), "spearman": spearman(x, y), "kendall_tau": tau,
            "gaussian_rho_from_tau": rho_g, "tails": tails, "crash": cc}


# ---------------------------------------------------------------- selftest
def _indep(n, seed):
    rng = random.Random(seed)
    return [rng.gauss(0, 1) for _ in range(n)], [rng.gauss(0, 1) for _ in range(n)]


def _crash_pair(n, seed, p_crash=0.06):
    """Mild everyday correlation plus a common shock that hits BOTH series only on bad days (Clayton-like)."""
    rng = random.Random(seed)
    x, y = [], []
    for _ in range(n):
        f = rng.gauss(0, 1)
        a, b = 0.3 * f + rng.gauss(0, 1), 0.3 * f + rng.gauss(0, 1)
        if rng.random() < p_crash:
            s = -(1.5 + abs(rng.gauss(0, 1.5)))
            a += s * (0.8 + 0.4 * rng.random())
            b += s * (0.8 + 0.4 * rng.random())
        x.append(a); y.append(b)
    return x, y


def _selftest() -> bool:
    ok_all = True

    def rep(name, ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {msg}")

    # 1 independent series: tail ratios ~1
    x, y = _indep(20000, 1)
    r = analyze(x, y, qs=(0.05, 0.10), n_sim=100000, seed=1)
    rat = [(t["lower_ratio"], t["upper_ratio"]) for t in r["tails"]]
    ok = all(0.7 <= a <= 1.3 and 0.7 <= b <= 1.3 for a, b in rat) and abs(r["kendall_tau"]) < 0.02
    rep("independent_baseline", ok, "q=.05 lo/up ratio %.2f/%.2f, q=.10 %.2f/%.2f, tau=%.4f (expect ~1, ~0)"
        % (rat[0][0], rat[0][1], rat[1][0], rat[1][1], r["kendall_tau"]))

    # 2 shared-crash pair: lower >> upper and lower > Gaussian-implied
    x, y = _crash_pair(20000, 2)
    r = analyze(x, y, qs=(0.025, 0.05), n_sim=100000, seed=2)
    t = r["tails"][1]
    ok = (t["lower"] > 2.0 * t["upper"] and t["lower"] > 1.5 * t["gaussian"]
          and r["tails"][0]["lower"] > 1.5 * r["tails"][0]["gaussian"])
    rep("crash_lower_tail", ok, "q=.05 lower=%.3f upper=%.3f gaussian=%.3f (tau=%.3f); q=.025 lower=%.3f gauss=%.3f"
        % (t["lower"], t["upper"], t["gaussian"], r["kendall_tau"], r["tails"][0]["lower"], r["tails"][0]["gaussian"]))
    c = r["crash"]
    ok = c["crash_corr"] > c["gaussian_crash_corr"] + 0.1
    rep("crash_corr_vs_gaussian", ok, "crash-day corr %.3f vs Gaussian-copula crash corr %.3f (full pearson %.3f)"
        % (c["crash_corr"], c["gaussian_crash_corr"], r["pearson"]))

    # 3 Kendall fast == brute force, incl. ties
    rng = random.Random(3)
    worst = 0.0
    for trial in range(30):
        n = rng.randint(5, 80)
        xs = [float(rng.randint(0, 6)) for _ in range(n)]
        ys = [float(rng.randint(0, 6)) + 0.5 * xs[i] * (trial % 2) for i in range(n)]
        if len(set(xs)) < 2 or len(set(ys)) < 2:
            continue
        worst = max(worst, abs(kendall_tau(xs, ys) - kendall_brute(xs, ys)))
    hand = kendall_tau([1, 2, 3], [1, 3, 2])
    rep("kendall_matches_bruteforce", worst < 1e-12 and abs(hand - 1 / 3) < 1e-12,
        "max |fast-brute| over 30 tied datasets = %.1e; tau([1,2,3],[1,3,2]) = %.4f (1/3)" % (worst, hand))

    # 4 ties: average ranks, perfect tau with ties, spearman on tied ranks
    rk = ranks([10, 20, 20, 30])
    tx = [1, 1, 2, 2, 3, 3, 3]
    ok = rk == [1.0, 2.5, 2.5, 4.0] and abs(kendall_tau(tx, tx) - 1) < 1e-12 and abs(spearman(tx, tx) - 1) < 1e-12
    rep("ties_handled", ok, "ranks([10,20,20,30])=%s, tau_b(x,x) with ties=%.3f" % (rk, kendall_tau(tx, tx)))

    # 5 monotone nonlinear transform: Pearson moves, ranks don't
    x, y = _indep(3000, 5)
    y = [0.7 * a + 0.7 * b for a, b in zip(x, y)]
    y2 = [math.exp(2.0 * v) for v in y]
    p1, p2 = pearson(x, y), pearson(x, y2)
    ds = abs(spearman(x, y) - spearman(x, y2))
    dk = abs(kendall_tau(x, y) - kendall_tau(x, y2))
    rep("monotone_invariance", abs(p1 - p2) > 0.2 and ds < 1e-12 and dk < 1e-12,
        "pearson %.3f -> %.3f after exp(); spearman/kendall change %.1e/%.1e" % (p1, p2, ds, dk))

    # 6 Gaussian-copula simulation agrees with quadrature; Gaussian data has lower ~ upper ~ implied
    sim = gaussian_tail_sim(0.5, (0.05,), 200000, 6)[0.05]
    ex = gaussian_tail_exact(0.5, 0.05)
    rng = random.Random(66)
    gx, gy = [], []
    for _ in range(20000):
        z = rng.gauss(0, 1)
        gx.append(z); gy.append(0.5 * z + math.sqrt(0.75) * rng.gauss(0, 1))
    r = analyze(gx, gy, qs=(0.10,), n_sim=100000, seed=6)
    t = r["tails"][0]
    ok = abs(sim - ex) < 0.01 and 0.85 < t["lower_vs_gaussian"] < 1.15 and 0.85 < t["upper_vs_gaussian"] < 1.15
    rep("gaussian_baseline", ok, "rho=.5 q=.05 sim %.4f vs quadrature %.4f; gaussian data q=.10 lower/gauss %.2f upper/gauss %.2f"
        % (sim, ex, t["lower_vs_gaussian"], t["upper_vs_gaussian"]))

    # 7 planted bad input rejected
    bad = []
    for args in (([1.0] * 50, [1.0] * 49), ([0.1, 0.2], [0.3, 0.4]), ([0.0] * 49 + [float("nan")], [0.0] * 50)):
        try:
            analyze(*args)
            bad.append("accepted")
        except ValueError as e:
            bad.append(str(e).split(":")[0])
    rep("bad_input_rejected", bad == ["length mismatch", "too short", "non-finite value in input"], "%s" % bad)

    # 8 deterministic with seed
    x, y = _crash_pair(2000, 8)
    a = analyze(x, y, n_sim=20000, seed=4)
    b = analyze(x, y, n_sim=20000, seed=4)
    rep("deterministic", json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), "two runs, seed=4, identical report")
    return ok_all


# ---------------------------------------------------------------- CLI
def _load(path, cols):
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    head, body = rows[0], rows[1:]
    try:
        [float(v) for v in head[:2]]
        body, head = rows, [f"c{i}" for i in range(len(rows[0]))]
    except ValueError:
        pass
    if cols:
        idx = [head.index(c) for c in cols]
    else:
        idx = [0, 1]
    xs, ys = [], []
    for r in body:
        if len(r) <= max(idx) or not r[idx[0]].strip() or not r[idx[1]].strip():
            continue
        xs.append(float(r[idx[0]])); ys.append(float(r[idx[1]]))
    return xs, ys


def main(argv):
    if not argv or argv[0] == "--selftest":
        ok = _selftest()
        print("SELFTEST", "OK" if ok else "FAILED")
        return 0 if ok else 1
    path, cols, qs, sims, seed = argv[0], None, (0.01, 0.025, 0.05, 0.10), 200000, 0
    i = 1
    while i < len(argv):
        if argv[i] == "--cols":
            cols = argv[i + 1].split(","); i += 2
        elif argv[i] == "--q":
            qs = tuple(float(v) for v in argv[i + 1].split(",")); i += 2
        elif argv[i] == "--sims":
            sims = int(argv[i + 1]); i += 2
        elif argv[i] == "--seed":
            seed = int(argv[i + 1]); i += 2
        else:
            print("unknown arg", argv[i]); return 2
    x, y = _load(path, cols)
    print(json.dumps(analyze(x, y, qs, sims, seed=seed), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
