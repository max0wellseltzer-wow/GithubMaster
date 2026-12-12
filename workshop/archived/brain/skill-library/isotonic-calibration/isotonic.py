"""Isotonic calibration of forecast scores by pool-adjacent-violators, pure stdlib.

A forecaster's scores are often well ranked but badly scaled (a "70%" call
that comes true 55% of the time). Isotonic regression fits the best
least-squares map from score to realized outcome rate subject only to being
monotone non-decreasing, using the pool-adjacent-violators algorithm (PAVA):
sort by score, pool tied scores, then merge any adjacent blocks whose means
decrease until the sequence is monotone. calibrate() maps new scores through
that step map by linear interpolation between fitted knots (clamped at the
ends). Optional per-sample weights. When the raw scores are probabilities, the
identity map is itself monotone, so the isotonic fit can never raise the
training Brier score; the report shows Brier before vs after and a binned
reliability table (with ECE) of the result. The fit is IN-SAMPLE - judge it on
held-out data, and expect overfitting with few samples per block.

Usage:
    from isotonic import fit_isotonic, calibrate, pava, brier, reliability
    model = fit_isotonic(scores, outcomes, weights=None)  # -> dict knots/values/report
    calibrate(model, new_scores)                           # -> calibrated probabilities
    pava([1, 3, 2, 4, 3, 5])                               # -> [1, 2.5, 2.5, 3.5, 3.5, 5]
    python isotonic.py --selftest
"""

import math
import random
import sys


def pava(y, w=None):
    """Weighted isotonic (non-decreasing) least-squares fit of y in given order."""
    n = len(y)
    if w is None:
        w = [1.0] * n
    if len(w) != n:
        raise ValueError("weights length does not match values")
    for v in list(y) + list(w):
        if math.isnan(float(v)) or math.isinf(float(v)):
            raise ValueError("values/weights contain NaN/inf")
    if any(not float(x) > 0 for x in w):
        raise ValueError("weights must be positive")
    means, wts, sizes = [], [], []
    for yi, wi in zip(y, w):
        means.append(float(yi))
        wts.append(float(wi))
        sizes.append(1)
        while len(means) > 1 and means[-2] > means[-1]:
            m2, w2, s2 = means.pop(), wts.pop(), sizes.pop()
            tw = wts[-1] + w2
            means[-1] = (means[-1] * wts[-1] + m2 * w2) / tw
            wts[-1] = tw
            sizes[-1] += s2
    out = []
    for m, s in zip(means, sizes):
        out.extend([m] * s)
    return out


def brier(probs, outcomes, weights=None):
    """(Weighted) mean squared error between probabilities and outcomes."""
    if len(probs) != len(outcomes):
        raise ValueError("length mismatch")
    w = weights or [1.0] * len(probs)
    return sum(wi * (p - o) ** 2 for p, o, wi in zip(probs, outcomes, w)) / sum(w)


def reliability(probs, outcomes, weights=None, bins=10):
    """Binned reliability table: rows (lo, hi, weight, mean_pred, outcome_rate), ECE."""
    w = weights or [1.0] * len(probs)
    acc = [[0.0, 0.0, 0.0] for _ in range(bins)]
    for p, o, wi in zip(probs, outcomes, w):
        k = min(bins - 1, max(0, int(p * bins)))
        acc[k][0] += wi
        acc[k][1] += wi * p
        acc[k][2] += wi * o
    tot = float(sum(w))
    rows, ece = [], 0.0
    for k, (ww, sp, so) in enumerate(acc):
        if ww > 0:
            mp, rate = sp / ww, so / ww
            rows.append((k / bins, (k + 1) / bins, ww, mp, rate))
            ece += ww / tot * abs(mp - rate)
    return {"rows": rows, "ece": ece}


def fit_isotonic(scores, outcomes, weights=None):
    """Fit a monotone non-decreasing map score -> outcome rate (IN-SAMPLE).

    Returns {knots, values, fitted (per training sample, input order),
    brier_before (if scores lie in [0,1]), brier_after, reliability_before,
    reliability_after, n_blocks}."""
    n = len(scores)
    if n == 0 or len(outcomes) != n:
        raise ValueError("scores and outcomes must be non-empty and the same length")
    w = [1.0] * n if weights is None else [float(x) for x in weights]
    if len(w) != n:
        raise ValueError("weights length does not match scores")
    xs = [float(s) for s in scores]
    ys = [float(o) for o in outcomes]
    for v in xs + ys + w:
        if math.isnan(v) or math.isinf(v):
            raise ValueError("inputs contain NaN/inf")
    if any(not x > 0 for x in w):
        raise ValueError("weights must be positive")
    order = sorted(range(n), key=lambda i: xs[i])
    knots, ky, kw = [], [], []
    for i in order:
        if knots and xs[i] == knots[-1]:
            tw = kw[-1] + w[i]
            ky[-1] = (ky[-1] * kw[-1] + ys[i] * w[i]) / tw
            kw[-1] = tw
        else:
            knots.append(xs[i])
            ky.append(ys[i])
            kw.append(w[i])
    values = pava(ky, kw)
    model = {"knots": knots, "values": values,
             "n_blocks": len(set(values))}
    fitted = calibrate(model, xs)
    model["fitted"] = fitted
    model["brier_after"] = brier(fitted, ys, w)
    model["reliability_after"] = reliability(fitted, ys, w)
    if all(0.0 <= x <= 1.0 for x in xs):
        model["brier_before"] = brier(xs, ys, w)
        model["reliability_before"] = reliability(xs, ys, w)
    else:
        model["brier_before"] = None
        model["reliability_before"] = None
    return model


def calibrate(model, scores):
    """Map scores through the fitted step map, interpolating between knots."""
    kx, kv = model["knots"], model["values"]
    out = []
    for s in scores:
        s = float(s)
        if s <= kx[0]:
            out.append(kv[0])
            continue
        if s >= kx[-1]:
            out.append(kv[-1])
            continue
        lo, hi = 0, len(kx) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if kx[mid] <= s:
                lo = mid
            else:
                hi = mid
        if kx[lo] == s:
            out.append(kv[lo])
        else:
            t = (s - kx[lo]) / (kx[hi] - kx[lo])
            out.append(kv[lo] + t * (kv[hi] - kv[lo]))
    return out


def _brute_isotonic(y, w):
    """Exact reference: fitted_i = max_{j<=i} min_{k>=i} wmean(y[j..k])."""
    n = len(y)
    out = []
    for i in range(n):
        best = -float("inf")
        for j in range(i + 1):
            m = float("inf")
            for k in range(i, n):
                sw = sum(w[j:k + 1])
                m = min(m, sum(y[t] * w[t] for t in range(j, k + 1)) / sw)
            best = max(best, m)
        out.append(best)
    return out


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    got = pava([1, 3, 2, 4, 3, 5])
    check("hand-worked PAVA [1,3,2,4,3,5] -> [1,2.5,2.5,3.5,3.5,5]",
          all(abs(a - b) < 1e-12 for a, b in zip(got, [1, 2.5, 2.5, 3.5, 3.5, 5])))
    rng = random.Random(42)
    worst = 0.0
    for _ in range(60):
        m = rng.randint(1, 9)
        y = [rng.random() for _ in range(m)]
        w = [rng.uniform(0.2, 3.0) for _ in range(m)]
        a, b = pava(y, w), _brute_isotonic(y, w)
        worst = max(worst, max(abs(p - q) for p, q in zip(a, b)))
    check("weighted PAVA equals brute-force max-min formula on 60 random arrays (max diff %.1e)" % worst,
          worst < 1e-12)
    w2 = pava([0.0, 1.0, 0.0], [1.0, 2.0, 1.0])
    w3 = pava([0.0, 1.0, 1.0, 0.0])
    check("weight 2 equals duplicating the sample", abs(w2[1] - w3[1]) < 1e-12 and abs(w2[2] - w3[3]) < 1e-12)
    # miscalibrated (overconfident) forecaster: true p = 0.5 + 0.5*(s-0.5)
    scores, outcomes = [], []
    for _ in range(3000):
        s = rng.random()
        p_true = 0.5 + 0.5 * (s - 0.5)
        scores.append(s)
        outcomes.append(1.0 if rng.random() < p_true else 0.0)
    model = fit_isotonic(scores, outcomes)
    f = model["fitted"]
    srt = [v for _, v in sorted(zip(scores, f))]
    check("fitted map is monotone non-decreasing in score",
          all(srt[i] <= srt[i + 1] + 1e-15 for i in range(len(srt) - 1)))
    check("training Brier drops for overconfident forecaster (%.4f -> %.4f)"
          % (model["brier_before"], model["brier_after"]),
          model["brier_after"] < model["brier_before"])
    never_up = True
    for _ in range(30):
        ss = [rng.random() for _ in range(40)]
        oo = [1.0 if rng.random() < rng.random() else 0.0 for _ in range(40)]
        ww = [rng.uniform(0.5, 2.0) for _ in range(40)]
        mm = fit_isotonic(ss, oo, ww)
        if mm["brier_after"] > mm["brier_before"] + 1e-12:
            never_up = False
    check("training Brier never increases (30 random weighted forecasters)", never_up)
    check("in-sample ECE after fitting %.2e < before %.4f"
          % (model["reliability_after"]["ece"], model["reliability_before"]["ece"]),
          model["reliability_after"]["ece"] < model["reliability_before"]["ece"])
    toy = fit_isotonic([0.1, 0.4, 0.4, 0.8], [0, 1, 0, 1])
    c = calibrate(toy, [0.0, 0.1, 0.25, 0.4, 0.6, 0.8, 1.0])
    check("calibrate: ties pooled, interpolates between knots, clamps ends",
          all(abs(a - b) < 1e-12 for a, b in zip(c, [0.0, 0.0, 0.25, 0.5, 0.75, 1.0, 1.0])))
    for desc, args in (("length mismatch", ([0.1, 0.2], [1])),
                       ("non-positive weight", ([0.1, 0.2], [0, 1], [1.0, 0.0])),
                       ("NaN score", ([0.1, float("nan")], [0, 1]))):
        try:
            fit_isotonic(*args)
            ok = False
        except ValueError:
            ok = True
        check("rejects %s" % desc, ok)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("usage: python isotonic.py [--selftest]  (import the functions for real use)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
