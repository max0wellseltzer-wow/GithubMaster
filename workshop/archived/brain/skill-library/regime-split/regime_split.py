"""regime_split - evaluate a strategy's returns conditional on regime labels (backs regime-split).

"It works in bull markets" is a claim about a CONDITIONAL edge, and it needs the same honesty as any edge:
per-regime n, mean, Sharpe, hit rate, max drawdown, and a block-bootstrap CI for the mean; a test of whether the
edge actually DIFFERS across regimes (a circular-shift permutation of the label sequence against the returns,
which keeps both series' own autocorrelation, plus a block-bootstrap CI for each pairwise mean difference); and
what share of total PnL came from each regime. Regimes with fewer than min_n observations are flagged
"too_few" and left out of every test.

Built-in labelers are CAUSAL: the label for return t uses returns 0..t-1 only.
  trend_labels(returns, window): sign of the slope of the trailing moving average of the log-price index
      (MA over prices t-w..t-1 minus MA over t-w-1..t-2) -> "up" / "down"; equivalently the sign of the
      trailing w-period return.
  vol_labels(returns, window): trailing realized vol (returns t-w..t-1) vs the expanding median of all
      trailing-vol values seen so far -> "high_vol" / "low_vol".
Warm-up observations get label None and are reported as "(unlabeled)". Paper-only research. Pure stdlib.

    from regime_split import regime_report, trend_labels, vol_labels
    regime_report(returns, labels, min_n=30, block=20, n_boot=1000, n_perm=999, seed=0, periods=252)
    python regime_split.py --selftest
    python regime_split.py data.csv --ret COL [--labels COL | --trend W | --vol W] [--block 20] [--min-n 30]
"""
from __future__ import annotations

import bisect
import csv
import json
import math
import random
import sys

UNLAB = "(unlabeled)"


# ---------------------------------------------------------------- labelers (causal)
def trend_labels(returns, window=50):
    n = len(returns)
    logp = [0.0]
    for r in returns:
        logp.append(logp[-1] + r)          # logp[t] = price index BEFORE return t is realized
    out = [None] * n
    for t in range(n):
        # MA ending at price t (uses returns < t) vs MA ending at price t-1
        if t - window - 1 < 0:
            continue
        slope = (logp[t] - logp[t - window]) / window   # = MA_t - MA_{t-1}
        out[t] = "up" if slope > 0 else "down"
    return out


def vol_labels(returns, window=50):
    n = len(returns)
    out = [None] * n
    hist = []
    for t in range(n):
        if t >= window:
            seg = returns[t - window:t]
            m = sum(seg) / window
            v = math.sqrt(sum((a - m) ** 2 for a in seg) / (window - 1))
            bisect.insort(hist, v)
            k = len(hist)
            med = hist[k // 2] if k % 2 else 0.5 * (hist[k // 2 - 1] + hist[k // 2])
            if k >= 10:
                out[t] = "high_vol" if v > med else "low_vol"
    return out


# ---------------------------------------------------------------- stats
def _max_dd(rs):
    peak = cum = dd = 0.0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def _basic(rs, periods):
    n = len(rs)
    m = sum(rs) / n
    sd = math.sqrt(sum((a - m) ** 2 for a in rs) / (n - 1)) if n > 1 else 0.0
    sh = m / sd if sd > 0 else float("nan")
    return {"n": n, "mean": m, "sd": sd, "sharpe": sh, "sharpe_ann": sh * math.sqrt(periods) if sd > 0 else float("nan"),
            "hit_rate": sum(1 for a in rs if a > 0) / n, "max_drawdown": _max_dd(rs), "pnl": sum(rs)}


def _pct(v, p):
    v = sorted(v)
    if not v:
        return float("nan")
    k = (len(v) - 1) * p
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def _between_ss(returns, labels, tested):
    s, c = {k: 0.0 for k in tested}, {k: 0 for k in tested}
    for r, l in zip(returns, labels):
        if l in s:
            s[l] += r; c[l] += 1
    tot_n = sum(c.values())
    if tot_n == 0:
        return 0.0
    g = sum(s.values()) / tot_n
    return sum(c[k] * (s[k] / c[k] - g) ** 2 for k in tested if c[k])


def regime_report(returns, labels, min_n=30, block=20, n_boot=1000, n_perm=999, level=0.95, seed=0, periods=252):
    n = len(returns)
    if len(labels) != n:
        raise ValueError(f"label length mismatch: {len(labels)} labels vs {n} returns")
    if n < 2 * block:
        raise ValueError(f"too short: n={n} < 2*block={2 * block}")
    rets = [float(r) for r in returns]
    if not all(math.isfinite(r) for r in rets):
        raise ValueError("non-finite return")
    labs = [UNLAB if l is None else str(l) for l in labels]
    keys = sorted(set(labs), key=lambda k: (k == UNLAB, k))
    rng = random.Random(f"regime_split/{seed}")   # namespaced so it never replays a caller's Random(seed) stream
    total = sum(rets)
    regimes = {}
    tested = []
    for k in keys:
        rs = [r for r, l in zip(rets, labs) if l == k]
        st = _basic(rs, periods)
        st["pnl_share"] = st["pnl"] / total if abs(total) > 1e-15 else None
        if k == UNLAB:
            st["status"] = "unlabeled (excluded from tests)"
        elif len(rs) < min_n:
            st["status"] = f"too_few (<{min_n}) - not tested"
        else:
            st["status"] = "tested"
            tested.append(k)
        regimes[k] = st

    # circular block bootstrap of (return, label) pairs -> per-regime means and pairwise differences
    nb = math.ceil(n / block)
    pre = {k: ([0.0] * (2 * n + 1), [0] * (2 * n + 1)) for k in tested}
    for k in tested:
        ps, pc = pre[k]
        for i in range(2 * n):
            r, l = rets[i % n], labs[i % n]
            ps[i + 1] = ps[i] + (r if l == k else 0.0)
            pc[i + 1] = pc[i] + (1 if l == k else 0)
    boots = {k: [] for k in tested}
    for _ in range(n_boot):
        starts = [rng.randrange(n) for _ in range(nb)]
        for k in tested:
            ps, pc = pre[k]
            s = c = 0
            for st in starts:
                s += ps[st + block] - ps[st]
                c += pc[st + block] - pc[st]
            boots[k].append(s / c if c else float("nan"))
    a = (1 - level) / 2
    for k in tested:
        bk = [v for v in boots[k] if v == v]
        lo, hi = _pct(bk, a), _pct(bk, 1 - a)
        regimes[k].update({"ci_lo": lo, "ci_hi": hi, "ci_excludes_0": lo > 0 or hi < 0})
    pairs = []
    for i, k1 in enumerate(tested):
        for k2 in tested[i + 1:]:
            d = [x - y for x, y in zip(boots[k1], boots[k2]) if x == x and y == y]
            lo, hi = _pct(d, a), _pct(d, 1 - a)
            pairs.append({"a": k1, "b": k2, "diff": regimes[k1]["mean"] - regimes[k2]["mean"],
                          "ci_lo": lo, "ci_hi": hi, "significant": lo > 0 or hi < 0})

    # circular-shift permutation of labels vs returns (keeps each series' autocorrelation)
    p_value = None
    if len(tested) >= 2 and n_perm > 0:
        obs = _between_ss(rets, labs, tested)
        min_shift = min(block, n // 4)
        ge = 0
        for _ in range(n_perm):
            s = rng.randrange(min_shift, n - min_shift + 1)
            sh = labs[s:] + labs[:s]
            if _between_ss(rets, sh, tested) >= obs - 1e-18:
                ge += 1
        p_value = (ge + 1) / (n_perm + 1)
    return {"n": n, "total_pnl": total, "regimes": regimes, "tested": tested, "pairwise": pairs,
            "perm_p_value": p_value,
            "params": {"min_n": min_n, "block": block, "n_boot": n_boot, "n_perm": n_perm, "level": level, "seed": seed}}


# ---------------------------------------------------------------- selftest
def _blocky_labels(n, rng, names=("A", "B"), mean_len=60):
    out, cur = [], rng.randrange(len(names))
    while len(out) < n:
        out += [names[cur]] * max(5, int(rng.expovariate(1 / mean_len)))
        cur = (cur + 1) % len(names)
    return out[:n]


def _selftest() -> bool:
    ok_all = True

    def rep(name, ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {msg}")

    # 1 edge only in regime A
    rng = random.Random(11)
    n = 3000
    labs = _blocky_labels(n, rng)
    rets = [rng.gauss(0.003 if l == "A" else 0.0, 0.01) for l in labs]
    r = regime_report(rets, labs, seed=1)
    A, B, pr = r["regimes"]["A"], r["regimes"]["B"], r["pairwise"][0]
    ok = A["ci_excludes_0"] and not B["ci_excludes_0"] and pr["significant"] and r["perm_p_value"] < 0.01
    rep("edge_in_one_regime", ok, "A mean %.5f CI [%.5f, %.5f]; B mean %.5f CI [%.5f, %.5f]; diff CI [%.5f, %.5f]; perm p=%.3f"
        % (A["mean"], A["ci_lo"], A["ci_hi"], B["mean"], B["ci_lo"], B["ci_hi"], pr["ci_lo"], pr["ci_hi"], r["perm_p_value"]))

    # 2 uniform edge: no regime difference
    rng = random.Random(12)
    labs = _blocky_labels(n, rng)
    rets = [rng.gauss(0.002, 0.01) for _ in labs]
    r = regime_report(rets, labs, seed=2)
    pr = r["pairwise"][0]
    ok = not pr["significant"] and r["perm_p_value"] > 0.05 and all(r["regimes"][k]["ci_excludes_0"] for k in "AB")
    rep("uniform_edge_no_difference", ok, "diff %.5f CI [%.5f, %.5f]; perm p=%.3f; both regime CIs exclude 0"
        % (pr["diff"], pr["ci_lo"], pr["ci_hi"], r["perm_p_value"]))

    # 3 false-positive rate of the permutation test over 100 null worlds (autocorrelated returns AND labels)
    rej = 0
    for w in range(100):
        rng = random.Random(1000 + w)
        labs = _blocky_labels(600, rng)
        e, rets = 0.0, []
        for _ in labs:
            e = 0.3 * e + rng.gauss(0, 0.01)
            rets.append(e + 0.001)
        rr = regime_report(rets, labs, n_boot=10, n_perm=99, seed=w)
        rej += rr["perm_p_value"] < 0.05
    rep("perm_test_size", rej <= 10, "%d/100 null worlds rejected at 5%% (expect ~5; allow <=10, P(>10|size 5%%)~1%%)" % rej)

    # 4 labelers are causal: rewriting returns t.. does not change labels 0..t
    rng = random.Random(4)
    base = [rng.gauss(0.0005, 0.01) for _ in range(800)]
    bad = 0
    for t in (60, 200, 455, 799):
        fut = base[:t] + [rng.gauss(0.05, 0.2) for _ in range(800 - t)]
        for f in (trend_labels, vol_labels):
            if f(base, 50)[:t + 1] != f(fut, 50)[:t + 1]:
                bad += 1
    tl = trend_labels(base, 50)
    rep("labelers_causal", bad == 0 and tl[50] is None and tl[51] is not None,
        "%d label changes at/before t after rewriting returns from t on (4 cut points x 2 labelers)" % bad)

    # 5 PnL shares sum to 1 (including the unlabeled warm-up bucket)
    lab_t = trend_labels(base, 50)
    r = regime_report(base, lab_t, n_boot=100, n_perm=99, seed=5)
    sh = {k: v["pnl_share"] for k, v in r["regimes"].items()}
    rep("pnl_shares_sum_to_1", abs(sum(sh.values()) - 1) < 1e-9,
        "shares %s sum=%.12f" % ({k: round(v, 3) for k, v in sh.items()}, sum(sh.values())))

    # 6 bad input: label length mismatch rejected; tiny regime flagged and not tested
    try:
        regime_report([0.01] * 100, ["A"] * 99)
        mm = "accepted"
    except ValueError as e:
        mm = str(e)
    rng = random.Random(6)
    labs = _blocky_labels(600, rng)
    for i in range(300, 305):
        labs[i] = "C"
    rets = [rng.gauss(0.001, 0.01) for _ in labs]
    r = regime_report(rets, labs, min_n=30, n_boot=100, n_perm=99, seed=6)
    C = r["regimes"]["C"]
    ok = mm.startswith("label length mismatch") and "C" not in r["tested"] and C["status"].startswith("too_few") \
        and "ci_lo" not in C and all(p["a"] != "C" and p["b"] != "C" for p in r["pairwise"])
    rep("bad_input_and_small_regime", ok, "mismatch -> '%s'; regime C n=%d status='%s'" % (mm, C["n"], C["status"]))

    # 7 deterministic with seed
    a = regime_report(rets, labs, n_boot=200, n_perm=199, seed=9)
    b = regime_report(rets, labs, n_boot=200, n_perm=199, seed=9)
    rep("deterministic", json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), "two runs, seed=9, identical report")
    return ok_all


# ---------------------------------------------------------------- CLI
def main(argv):
    if not argv or argv[0] == "--selftest":
        ok = _selftest()
        print("SELFTEST", "OK" if ok else "FAILED")
        return 0 if ok else 1
    path = argv[0]
    opts = {"--ret": None, "--labels": None, "--trend": None, "--vol": None, "--block": "20", "--min-n": "30",
            "--seed": "0", "--periods": "252"}
    i = 1
    while i < len(argv):
        if argv[i] not in opts:
            print("unknown arg", argv[i]); return 2
        opts[argv[i]] = argv[i + 1]; i += 2
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    col = opts["--ret"] or list(rows[0].keys())[0]
    rows = [r for r in rows if r[col].strip()]
    rets = [float(r[col]) for r in rows]
    if opts["--labels"]:
        labs = [r[opts["--labels"]] or None for r in rows]
    elif opts["--vol"]:
        labs = vol_labels(rets, int(opts["--vol"]))
    else:
        labs = trend_labels(rets, int(opts["--trend"] or 50))
    rep = regime_report(rets, labs, min_n=int(opts["--min-n"]), block=int(opts["--block"]),
                        seed=int(opts["--seed"]), periods=int(opts["--periods"]))
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
