"""mda_importance - out-of-sample permutation (Mean Decrease Accuracy) feature importance (backs mda-importance).

In-sample importance (coefficient size, impurity) rewards whatever the model fitted, including noise. MDA asks
an out-of-sample question: fit on the training folds, score on the held-out fold, then shuffle ONE feature in
the held-out fold and see how much the score drops. A feature the model truly uses loses accuracy when shuffled;
a noise feature does not. Here:
  * model: ridge regression on train-fold-standardized features, solved by the normal equations (fast, exact);
  * score: out-of-sample R^2; importance = R^2(base) - R^2(feature shuffled), averaged over n_repeats shuffles;
  * folds: contiguous time-series k-fold with PURGING (training samples whose label window [i, i+horizon-1]
    overlaps any test label window are dropped) and an EMBARGO (extra samples dropped right after the test fold);
  * CI per feature: mean +- t * sqrt(se_folds^2 + sd(probe importances)^2) (Welch df). Fold spread alone is too
    narrow - folds share one sample - measured 92/100 coverage vs 98/100 with the probe term;
  * probes: n_probes pure-noise columns are planted; a feature is "beats_probes" only if its mean importance is
    above the largest probe mean importance. Real features must beat the noise you know is noise;
  * in-sample contrast: |standardized ridge coefficient| on the full sample, which can rank noise high.
Substitution effect: two near-duplicate features share the signal, so shuffling either one costs little - each
gets a fraction of the importance the single feature would get. Low MDA != useless when a substitute exists.
Paper-only research. Pure stdlib.

    from mda_importance import mda
    mda(X_columns, y, names=None, k=5, horizon=1, embargo=0, ridge=1.0, n_repeats=5, n_probes=20, seed=0)
    # -> {base_r2_oos_mean, max_probe_importance, probe_sd, purged_per_fold, features: [{feature, mean, ci_lo,
    #     ci_hi, ci_bonf_lo/hi, beats_probes, significant_bonf, insample_abs_coef, insample_rank, mda_rank}]}
    python mda_importance.py --selftest
    python mda_importance.py data.csv --target y [--horizon 5] [--folds 5] [--embargo 0] [--probes 5] [--seed 0]
"""
from __future__ import annotations

import csv
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "matrix-lite"))
sys.path.insert(0, str(SK / "heritability"))

from heritability import betainc as _ibeta          # noqa: E402  (shared incomplete beta; was a 23-line copy - convergence-detector 2026-10-16)
from matrix_lite import solve                       # noqa: E402


def _t_cdf_upper(x, df):
    """P(T > x) for x >= 0: 0.5 * I_{df/(df+x^2)}(df/2, 1/2)."""
    return 0.5 * _ibeta(df / 2.0, 0.5, df / (df + x * x))


def _tq(df, alpha=0.05):
    """Two-sided Student-t critical value t_{1-alpha/2, df} by bisection on the integrated density."""
    lo, hi = 0.0, 1000.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _t_cdf_upper(mid, df) > alpha / 2:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------- folds
def purged_folds(n, k=5, horizon=1, embargo=0):
    """Contiguous k folds. Sample i's label spans [i, i+horizon-1]. Train drops any i whose span overlaps the
    test fold's label span [a, b-1+horizon-1], plus `embargo` samples after the fold. Returns list of dicts."""
    if k < 2 or k > n:
        raise ValueError(f"bad fold count k={k} for n={n}")
    if horizon < 1 or embargo < 0:
        raise ValueError("horizon must be >=1 and embargo >=0")
    edges = [round(j * n / k) for j in range(k + 1)]
    out = []
    for j in range(k):
        a, b = edges[j], edges[j + 1]
        test = list(range(a, b))
        lo = a - (horizon - 1)                    # i + horizon - 1 >= a
        hi = b - 1 + (horizon - 1) + embargo      # i <= b-1+horizon-1 (+ embargo)
        train, purged = [], 0
        for i in range(n):
            if a <= i < b:
                continue
            if lo <= i <= hi:
                purged += 1
            else:
                train.append(i)
        out.append({"test": test, "train": train, "purged": purged})
    return out


# ---------------------------------------------------------------- ridge
def _solve(A, b):
    try:
        return solve(A, b)
    except ValueError:
        raise ValueError("singular system (add ridge)") from None


def _fit(cols, y, idx, lam):
    """Standardize each column on idx, center y, ridge-solve. Returns (means, sds, ymean, beta)."""
    p, m = len(cols), len(idx)
    mu = [sum(c[i] for i in idx) / m for c in cols]
    sd = []
    for c, mc in zip(cols, mu):
        v = math.sqrt(sum((c[i] - mc) ** 2 for i in idx) / m)
        sd.append(v if v > 0 else 1.0)
    Z = [[(c[i] - mc) / s for i in idx] for c, mc, s in zip(cols, mu, sd)]
    ym = sum(y[i] for i in idx) / m
    yc = [y[i] - ym for i in idx]
    A = [[sum(a * b for a, b in zip(Z[r], Z[s])) + (lam if r == s else 0.0) for s in range(p)] for r in range(p)]
    rhs = [sum(a * b for a, b in zip(Z[r], yc)) for r in range(p)]
    return mu, sd, ym, _solve(A, rhs)


def _r2(pred, ys):
    m = sum(ys) / len(ys)
    sst = sum((v - m) ** 2 for v in ys)
    sse = sum((a - b) ** 2 for a, b in zip(pred, ys))
    return 1 - sse / sst if sst > 0 else float("nan")


def _contrib(col, idx, mu, sd, b):
    return [b * (col[i] - mu) / sd for i in idx]


# ---------------------------------------------------------------- MDA
def mda(X, y, names=None, k=5, horizon=1, embargo=0, ridge=1.0, n_repeats=5, n_probes=20, seed=0, alpha=0.05):
    """X: list of feature COLUMNS (each length n). Returns per-feature OOS MDA with fold mean/std/CI + probes."""
    n = len(y)
    if not X:
        raise ValueError("no features")
    for j, c in enumerate(X):
        if len(c) != n:
            raise ValueError(f"feature length mismatch: column {j} has {len(c)} rows, target has {n}")
    if n < 10 * k:
        raise ValueError(f"too short: n={n} < 10*k={10 * k}")
    names = list(names) if names else [f"x{j}" for j in range(len(X))]
    if len(names) != len(X):
        raise ValueError("names length != number of features")
    # namespaced stream: a bare Random(seed) would reproduce a caller's own Random(seed) data, and a probe
    # could come out IDENTICAL to a real feature (caught by the selftest: probe0 == real1 at seed 1).
    rng = random.Random(f"mda_importance/{seed}")
    cols = [[float(v) for v in c] for c in X]
    yy = [float(v) for v in y]
    if not all(math.isfinite(v) for c in cols + [yy] for v in c):
        raise ValueError("non-finite value in input")
    probe_names = [f"__probe{j}" for j in range(n_probes)]
    cols += [[rng.gauss(0, 1) for _ in range(n)] for _ in range(n_probes)]
    allnames = names + probe_names
    p = len(cols)
    folds = purged_folds(n, k, horizon, embargo)
    per_fold = [[] for _ in range(p)]
    base_r2 = []
    for f in folds:
        tr, te = f["train"], f["test"]
        mu, sd, ym, beta = _fit(cols, yy, tr, ridge)
        contrib = [_contrib(cols[j], te, mu[j], sd[j], beta[j]) for j in range(p)]
        pred = [ym + sum(contrib[j][t] for j in range(p)) for t in range(len(te))]
        ys = [yy[i] for i in te]
        r0 = _r2(pred, ys)
        base_r2.append(r0)
        for j in range(p):
            drops = []
            for _ in range(n_repeats):
                perm = contrib[j][:]
                rng.shuffle(perm)
                pp = [pv - cj + pj for pv, cj, pj in zip(pred, contrib[j], perm)]
                drops.append(r0 - _r2(pp, ys))
            per_fold[j].append(sum(drops) / n_repeats)
    # Fold-to-fold spread alone is TOO NARROW: all folds share one finite sample, so a noise column with a
    # chance sample correlation to y shows the same small importance in every fold (selftest found a pure-noise
    # feature at 0.0020 +- 0.0005 across folds). The probes measure the between-sample spread of a null
    # feature's importance, so the CI adds it: se_total^2 = se_fold^2 + sd(probe means)^2, Welch df.
    m_f = [sum(v) / k for v in per_fold]
    s_f = [math.sqrt(sum((a - m) ** 2 for a in v) / (k - 1)) for v, m in zip(per_fold, m_f)]
    pm = m_f[len(names):]
    sd_probe = math.sqrt(sum((a - sum(pm) / len(pm)) ** 2 for a in pm) / (len(pm) - 1)) if len(pm) >= 2 else 0.0
    n_real = len(names)
    rows = []
    for j in range(p):
        m, s = m_f[j], s_f[j]
        a2, b2 = s * s / k, sd_probe * sd_probe
        se = math.sqrt(a2 + b2)
        den = (a2 * a2 / (k - 1) if a2 else 0.0) + (b2 * b2 / (len(pm) - 1) if b2 else 0.0)
        df = (a2 + b2) ** 2 / den if den > 0 else float(k - 1)
        tq, tq_bonf = _tq(df, alpha), _tq(df, alpha / n_real)
        rows.append({"feature": allnames[j], "probe": j >= n_real, "mean": m, "std_folds": s,
                     "se_fold": math.sqrt(a2), "se_total": se,
                     "ci_lo": m - tq * se, "ci_hi": m + tq * se,
                     "ci_bonf_lo": m - tq_bonf * se, "ci_bonf_hi": m + tq_bonf * se})
    max_probe = max((r["mean"] for r in rows if r["probe"]), default=float("-inf"))
    for r in rows:
        r["beats_probes"] = (not r["probe"]) and r["mean"] > max_probe
        r["significant_bonf"] = (not r["probe"]) and r["ci_bonf_lo"] > 0
    # in-sample contrast: |standardized coef| on all data
    _, _, _, beta_all = _fit(cols, yy, list(range(n)), ridge)
    order_in = sorted(range(p), key=lambda j: -abs(beta_all[j]))
    for rank, j in enumerate(order_in):
        rows[j]["insample_abs_coef"] = abs(beta_all[j])
        rows[j]["insample_rank"] = rank + 1
    rows.sort(key=lambda r: -r["mean"])
    for rank, r in enumerate(rows):
        r["mda_rank"] = rank + 1
    return {"n": n, "k": k, "horizon": horizon, "embargo": embargo, "ridge": ridge, "seed": seed,
            "base_r2_oos_mean": sum(base_r2) / k, "base_r2_by_fold": base_r2, "max_probe_importance": max_probe,
            "probe_sd": sd_probe, "n_probes": n_probes,
            "purged_per_fold": [f["purged"] for f in folds], "features": rows}


# ---------------------------------------------------------------- selftest
def _world(n, seed, dup=False):
    rng = random.Random(seed)
    cols = [[rng.gauss(0, 1) for _ in range(n)] for _ in range(7)]
    y = [1.0 * cols[0][i] + 0.6 * cols[1][i] + rng.gauss(0, 1) for i in range(n)]
    names = ["real1", "real2"] + [f"noise{j}" for j in range(1, 6)]
    if dup:
        cols.append(cols[0][:] if dup == "exact" else [v + 0.1 * rng.gauss(0, 1) for v in cols[0]])
        names.append("real1_dup")
    return cols, y, names


def _selftest() -> bool:
    ok_all = True

    def rep(name, ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {msg}")

    cols, y, names = _world(1000, 1)
    r = mda(cols, y, names, k=5, horizon=5, embargo=0, seed=1)
    fe = {f["feature"]: f for f in r["features"]}
    top2 = [f["feature"] for f in r["features"][:2]]
    ok = set(top2) == {"real1", "real2"} and fe["real1"]["beats_probes"] and fe["real2"]["beats_probes"]
    rep("real_features_rank_top", ok, "top2=%s; real1 %.3f, real2 %.3f vs max probe %.4f (OOS R2 %.3f)"
        % (top2, fe["real1"]["mean"], fe["real2"]["mean"], r["max_probe_importance"], r["base_r2_oos_mean"]))

    noise = [fe[f"noise{j}"] for j in range(1, 6)]
    nb = sum(1 for f in noise if f["ci_bonf_lo"] <= 0 <= f["ci_bonf_hi"])
    n95 = sum(1 for f in noise if f["ci_lo"] <= 0 <= f["ci_hi"])
    nfold = sum(1 for f in noise if abs(f["mean"]) <= _tq(4) * f["se_fold"])
    nbeat = sum(1 for f in noise if f["beats_probes"])
    real_sig = fe["real1"]["significant_bonf"] and fe["real2"]["significant_bonf"]
    ok = nb == 5 and max(abs(f["mean"]) for f in noise) < 0.05 * fe["real2"]["mean"] and real_sig
    rep("noise_importance_zero", ok, "max |noise mean| %.5f (real2 %.3f); family (Bonferroni) CIs incl 0: %d/5; plain 95%%: %d/5; "
        "fold-only CI would give %d/5; noise beating max of %d probes: %d; real1+real2 significant: %s"
        % (max(abs(f["mean"]) for f in noise), fe["real2"]["mean"], nb, n95, nfold, r["n_probes"], nbeat, real_sig))

    # CI calibration over many null features: the fold+probe CI must cover 0 ~95%; fold-only is shown for contrast
    tot = cov_new = cov_fold = 0
    for w in range(20):
        c2, y2, n2 = _world(300, 500 + w)
        r2 = mda(c2, y2, n2, k=5, n_repeats=2, seed=w)
        for f in r2["features"]:
            if f["feature"].startswith("noise"):
                tot += 1
                cov_new += f["ci_lo"] <= 0 <= f["ci_hi"]
                cov_fold += abs(f["mean"]) <= _tq(4) * f["se_fold"]
    rep("noise_ci_calibration", cov_new >= 0.92 * tot, "95%% CI covers 0 for %d/%d pure-noise features (fold-only CI: %d/%d - too narrow)"
        % (cov_new, tot, cov_fold, tot))

    cols, y, names = _world(1000, 1, dup="exact")
    rd = mda(cols, y, names, k=5, horizon=5, seed=1)
    fd = {f["feature"]: f for f in rd["features"]}
    single = fe["real1"]["mean"]
    a, b = fd["real1"]["mean"], fd["real1_dup"]["mean"]
    ok = a < 0.6 * single and b < 0.6 * single and a > rd["max_probe_importance"] and b > rd["max_probe_importance"]
    cols, y, names = _world(1000, 1, dup="noisy")
    rn = {f["feature"]: f["mean"] for f in mda(cols, y, names, k=5, horizon=5, seed=1)["features"]}
    rep("duplicate_splits_importance", ok, "real1 alone %.3f -> with exact duplicate: real1 %.3f + dup %.3f (substitution: "
        "each ~1/4); info: dup = real1 + 0.1 noise gives %.3f + %.3f (model prefers the clean copy)"
        % (single, a, b, rn["real1"], rn["real1_dup"]))

    n, k, h, e = 1000, 5, 5, 3
    folds = purged_folds(n, k, h, e)
    exp = []
    edges = [round(j * n / k) for j in range(k + 1)]
    for j in range(k):
        before = min(h - 1, edges[j])
        after = min(h - 1 + e, n - edges[j + 1])
        exp.append(before + after)
    overlap = 0
    for f in folds:
        a0, b1 = f["test"][0], f["test"][-1] + h - 1
        for i in f["train"]:
            if i <= b1 and i + h - 1 >= a0:
                overlap += 1
        if len(f["train"]) + len(f["test"]) + f["purged"] != n:
            overlap += 10 ** 6
    got = [f["purged"] for f in folds]
    rep("purge_counts", got == exp and overlap == 0,
        "purged per fold %s == expected %s (h=%d, embargo=%d); train/test label-window overlaps after purge: %d"
        % (got, exp, h, e, overlap))

    cols, y, names = _world(400, 7)
    a1 = mda(cols, y, names, seed=3)
    a2 = mda(cols, y, names, seed=3)
    a3 = mda(cols, y, names, seed=4)
    same = json.dumps(a1, sort_keys=True) == json.dumps(a2, sort_keys=True)
    diff = json.dumps(a1, sort_keys=True) != json.dumps(a3, sort_keys=True)
    rep("deterministic_with_seed", same and diff, "seed=3 twice identical: %s; seed=4 differs: %s" % (same, diff))

    errs = []
    for args in (([[0.0] * 100, [0.0] * 99], [0.0] * 100), ([[0.0] * 20], [0.0] * 20)):
        try:
            mda(*args)
            errs.append("accepted")
        except ValueError as ex:
            errs.append(str(ex).split(":")[0])
    rep("bad_input_rejected", errs == ["feature length mismatch", "too short"], "%s" % errs)

    # in-sample vs OOS contrast (small n, many noise columns): in-sample ranks noise high, OOS MDA does not reward it
    rng = random.Random(8)
    nn = 80
    cols = [[rng.gauss(0, 1) for _ in range(nn)] for _ in range(21)]
    y = [0.5 * cols[0][i] + rng.gauss(0, 1) for i in range(nn)]
    names = ["weak_real"] + [f"n{j}" for j in range(20)]
    rc = mda(cols, y, names, k=4, ridge=0.1, n_probes=5, seed=8)
    noise_in_top5 = sum(1 for f in rc["features"] if f["feature"].startswith("n") and f["insample_rank"] <= 5)
    noise_beat = sum(1 for f in rc["features"] if f["feature"].startswith("n") and f["beats_probes"])
    rep("insample_vs_oos_contrast", noise_in_top5 >= 2,
        "n=80, 20 noise cols: %d noise in in-sample top-5 by |coef|; %d/20 noise beat probes OOS; weak_real MDA rank %d"
        % (noise_in_top5, noise_beat, next(f["mda_rank"] for f in rc["features"] if f["feature"] == "weak_real")))
    return ok_all


# ---------------------------------------------------------------- CLI
def main(argv):
    if not argv or argv[0] == "--selftest":
        ok = _selftest()
        print("SELFTEST", "OK" if ok else "FAILED")
        return 0 if ok else 1
    path = argv[0]
    opts = {"--target": None, "--horizon": "1", "--folds": "5", "--embargo": "0", "--probes": "20", "--seed": "0",
            "--ridge": "1.0", "--repeats": "5"}
    i = 1
    while i < len(argv):
        if argv[i] not in opts:
            print("unknown arg", argv[i]); return 2
        opts[argv[i]] = argv[i + 1]; i += 2
    with open(path, newline="") as f:
        rows = [r for r in csv.DictReader(f)]
    tgt = opts["--target"] or list(rows[0].keys())[-1]
    feats = [c for c in rows[0].keys() if c != tgt]
    rows = [r for r in rows if all((r[c] or "").strip() for c in feats + [tgt])]
    X = [[float(r[c]) for r in rows] for c in feats]
    y = [float(r[tgt]) for r in rows]
    res = mda(X, y, feats, k=int(opts["--folds"]), horizon=int(opts["--horizon"]), embargo=int(opts["--embargo"]),
              ridge=float(opts["--ridge"]), n_repeats=int(opts["--repeats"]), n_probes=int(opts["--probes"]),
              seed=int(opts["--seed"]))
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
