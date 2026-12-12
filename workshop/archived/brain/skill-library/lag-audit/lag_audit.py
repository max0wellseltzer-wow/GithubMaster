"""lag_audit - how much of the past does an indicator waste by reacting LATER than it has to? (backs the lag-audit
skill; light-cone reversed).

light-cone forbids a value from using the future. lag-audit looks the other way along the time axis: given that a
function is causal, how many bars behind the news does it run, and is that delay the price of its smoothing or
just waste? For a per-index function f(series) -> list of the same length:

  1. causality first, via light-cone's probe. A function that looks ahead shows zero or NEGATIVE lag; that is
     reported as LOOK-AHEAD, never as "fast".
  2. impulse response h[k] (one bar bumped by `amp` on a flat `base`): centroid lag sum(k*h)/sum(h) (the group
     delay at low frequency), peak delay, and noise ratio v = sum(h^2)/sum(h)^2 (variance kept from white noise:
     1 = no smoothing, 0.1 = an SMA(10)).
  3. step response: bars until 50% of the final move (linearly interpolated) and overshoot.
  4. reference: the EWMA with the SAME noise ratio (alpha = 2v/(1+v)), whose lag is (1-alpha)/alpha. Lag cost =
     centroid lag - reference lag, in bars. Positive = the function is slower than an EWMA that smooths as much
     (wasted past). About zero = efficient (an SMA(N) matches EWMA(2/(N+1)) exactly). Negative = faster than the
     EWMA at equal smoothing, which a causal filter only buys with overshoot (DEMA, Hull) - read the overshoot.
  5. optional real data: cross-correlation of output changes against input changes gives the lag on that data.

    from lag_audit import measure, report
    rep = measure(lambda s: my_indicator(s))          # {verdict, causal, lag, lag_step50, ref_lag, lag_cost, ...}
    rep = measure(f, real=prices)                     # adds xcorr_lag measured on the real series
    python lag_audit.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "light-cone"))
from lightcone import probe  # noqa: E402


def _resp(f, x, n):
    y = f(x)
    if len(y) != n:
        raise ValueError("f must return one output per input index")
    if any(v is not None and not math.isfinite(v) for v in y):
        raise ValueError("f returned a non-finite value on a flat input")
    return y


def _walk(n, seed):
    rng, x = random.Random(seed), [100.0]
    for _ in range(n - 1):
        x.append(x[-1] * math.exp(rng.gauss(0, .01)))
    return x


def measure(f, n=400, at=None, base=100.0, amp=1.0, real=None, max_lag=None, tol=0.5,
            seed="lag_audit/probe") -> dict:
    """Lag profile of f. `at` = event index (default n//4, after any warm-up); outputs that are None count as 0
    response. tol = bars of lag cost treated as 'efficient'."""
    if n < 40:
        raise ValueError("need n >= 40 bars to measure lag")
    at = n // 4 if at is None else at
    pr = probe(f, _walk(n, seed))
    flat = [base] * n
    y0 = _resp(f, flat, n)
    ref = [v for v in y0 if v is not None]
    if not ref:
        raise ValueError("f returned no values on a flat input")
    lvl = ref[-1]
    g = lambda y, k: lvl if y[k] is None else y[k]
    st = flat[:at] + [base + amp] * (n - at)
    ys = _resp(f, st, n)
    yfin = [w for w in ys if w is not None][-1] - lvl
    frac = [(g(ys, k) - lvl) / yfin if yfin else 0.0 for k in range(n)]
    step50 = None
    for k in range(n):
        if frac[k] >= .5:
            prev = frac[k - 1] if k else 0.0
            step50 = (k - 1 + (.5 - prev) / (frac[k] - prev) if k and frac[k] != prev else k) - at
            break
    imp = flat[:]
    imp[at] += amp
    yi = _resp(f, imp, n)
    h = {k - at: (g(yi, k) - g(y0, k)) / amp for k in range(n)}
    h_from = "impulse"
    if abs(sum(h.values())) < 1e-9:      # e.g. a running median swallows a 1-bar spike: use the step's increments
        h = {k - at: (g(ys, k) - (g(ys, k - 1) if k else lvl)) / amp for k in range(n)}
        h_from = "step"
    s = sum(h.values())
    if abs(s) < 1e-9:
        raise ValueError("impulse and step responses sum to ~0 (f differences or detrends; lag is undefined)")
    lag = sum(k * w for k, w in h.items()) / s
    peak = max(h, key=lambda k: abs(h[k]))
    v = sum(w * w for w in h.values()) / (s * s)
    overshoot = max(0.0, max(frac[at:]) - 1.0)
    # linearity: doubling the bump should double the response
    imp2 = flat[:]
    imp2[at] += 2 * amp
    y2 = _resp(f, imp2, n)
    linear = h_from == "impulse" and all(abs((g(y2, k) - g(y0, k)) - 2 * h[k - at] * amp) <= 1e-6 * max(1.0, abs(base))
                 for k in range(n))
    alpha = min(1.0, 2 * v / (1 + v))
    ref_lag = (1 - alpha) / alpha
    out = {"causal": pr["causal"], "lag": lag, "lag_step50": step50, "impulse_peak": peak, "noise_ratio": v,
           "overshoot": overshoot, "linear": linear, "h_from": h_from, "ref_alpha": alpha, "ref_lag": ref_lag,
           "lag_cost": lag - ref_lag, "lookahead_cut": pr["violations"][0] if pr["violations"] else None}
    if real is not None:
        out["xcorr_lag"] = xcorr_lag(f, real, max_lag or max(10, int(4 * max(ref_lag, lag, 1))))
    out["verdict"] = ("LOOK-AHEAD" if not pr["causal"] else "LAGGY" if out["lag_cost"] > tol else
                      "FASTER-THAN-EWMA" if out["lag_cost"] < -tol else "EFFICIENT")
    return out


def xcorr_lag(f, series, max_lag=40) -> dict:
    """On real data: correlate output changes dy[t] with input changes dx[t-k], k = 0..max_lag; return the peak k
    and the centroid of the positive correlations (both in bars)."""
    x = list(series)
    y = f(x)
    if len(y) != len(x):
        raise ValueError("f must return one output per input index")
    idx = [t for t in range(1 + max_lag, len(x)) if y[t] is not None and y[t - 1] is not None]
    if len(idx) < 30:
        raise ValueError("too few defined outputs for a cross-correlation")
    dy = {t: y[t] - y[t - 1] for t in idx}
    dx = [0.0] + [x[t] - x[t - 1] for t in range(1, len(x))]
    my = sum(dy.values()) / len(idx)
    sy = math.sqrt(sum((dy[t] - my) ** 2 for t in idx)) or 1.0
    cs = {}
    for k in range(max_lag + 1):
        xs = [dx[t - k] for t in idx]
        mx = sum(xs) / len(xs)
        sx = math.sqrt(sum((a - mx) ** 2 for a in xs)) or 1.0
        cs[k] = sum((dy[t] - my) * (a - mx) for t, a in zip(idx, xs)) / (sy * sx)
    pos = {k: c for k, c in cs.items() if c > 0}
    return {"peak": max(cs, key=cs.get), "centroid": sum(k * c for k, c in pos.items()) / sum(pos.values())
            if pos else None, "corr": cs}


def report(rep, name="f") -> str:
    if rep["verdict"] == "LOOK-AHEAD":
        c = rep["lookahead_cut"]
        return (f"{name}: LOOK-AHEAD - output at index {c['first_changed_index']} changed when only bars after "
                f"{c['cut']} were rewritten; its measured lag {rep['lag']:+.2f} is borrowed from the future, not speed")
    s50 = "n/a" if rep["lag_step50"] is None else f"{rep['lag_step50']:.2f}"
    line = (f"{name}: {rep['verdict']} - lag {rep['lag']:.2f} bars (step 50% at {s50}, peak {rep['impulse_peak']}), "
            f"noise ratio {rep['noise_ratio']:.3f}; matched EWMA(alpha={rep['ref_alpha']:.3f}) lag {rep['ref_lag']:.2f} "
            f"-> lag cost {rep['lag_cost']:+.2f} bars, overshoot {rep['overshoot']:.1%}")
    if not rep["linear"]:
        line += "  [nonlinear: impulse numbers are approximate]"
    if "xcorr_lag" in rep:
        xc = rep["xcorr_lag"]
        line += f"\n   on real data: xcorr peak at {xc['peak']} bars, centroid {xc['centroid']:.2f}"
    return line


# ---------------------------------------------------------------- selftest
def _sma(w):
    return lambda s: [None if i < w - 1 else sum(s[i - w + 1:i + 1]) / w for i in range(len(s))]


def _ewma(a):
    def f(s):
        out, m = [], None
        for v in s:
            m = v if m is None else (1 - a) * m + a * v
            out.append(m)
        return out
    return f


def _selftest() -> bool:
    ok = {}
    rng = random.Random("lag_audit/selftest")
    sma = measure(_sma(10))
    ok["SMA(10): lag 4.5 bars, step 50% at 4, lag cost ~0 vs matched EWMA (EFFICIENT)"] = (
        abs(sma["lag"] - 4.5) < 1e-9 and abs(sma["lag_step50"] - 4) < 1e-9 and abs(sma["lag_cost"]) < 1e-6
        and sma["verdict"] == "EFFICIENT")
    ew = measure(_ewma(.2))
    ok["EWMA(alpha=0.2): lag (1-a)/a = 4.0 and it is its own reference"] = (
        abs(ew["lag"] - 4.0) < 1e-6 and abs(ew["ref_alpha"] - .2) < 1e-6 and ew["verdict"] == "EFFICIENT")
    idn = measure(lambda s: list(s))
    ok["identity: lag 0, noise ratio 1, cost 0"] = idn["lag"] == 0 and idn["noise_ratio"] == 1 and idn["lag_cost"] == 0

    def centred(s, w=5):
        return [None if i < w or i + w >= len(s) else sum(s[i - w:i + w + 1]) / (2 * w + 1) for i in range(len(s))]
    cm = measure(centred)
    ok["planted look-ahead: centred MA is LOOK-AHEAD (lag ~0 is not reported as fast)"] = (
        cm["verdict"] == "LOOK-AHEAD" and abs(cm["lag"]) < 1e-9)
    fut = measure(lambda s: [s[min(i + 3, len(s) - 1)] for i in range(len(s))])
    ok["planted look-ahead: a 3-bar future shift shows lag -3 and is LOOK-AHEAD"] = (
        fut["verdict"] == "LOOK-AHEAD" and abs(fut["lag"] + 3) < 1e-9)
    e = _ewma(.2)
    lazy = measure(lambda s: [None if i < 3 else v for i, v in enumerate([None] * 3 + e(s)[:-3])])
    ok["planted waste: EWMA delayed 3 bars costs +3 bars (LAGGY)"] = (
        abs(lazy["lag_cost"] - 3) < 1e-6 and lazy["verdict"] == "LAGGY")

    def dema(s, a=.2):
        e1 = _ewma(a)(s)
        e2 = _ewma(a)(e1)
        return [2 * p - q for p, q in zip(e1, e2)]
    dm = measure(dema)
    ok["DEMA beats the matched EWMA on lag only by overshooting"] = (
        dm["verdict"] == "FASTER-THAN-EWMA" and dm["overshoot"] > .05)
    x = [100.0]
    for _ in range(1499):
        x.append(x[-1] + rng.gauss(0, 1))
    xc = measure(_sma(10), real=x)["xcorr_lag"]
    ok["real data: SMA(10) cross-correlation centroid ~4.5 bars"] = abs(xc["centroid"] - 4.5) < 1.0
    med = measure(lambda s: [sorted(s[max(0, i - 4):i + 1])[len(s[max(0, i - 4):i + 1]) // 2] for i in range(len(s))])
    ok["a running median(5) is flagged nonlinear; step-derived lag 2 bars"] = (
        not med["linear"] and med["h_from"] == "step" and abs(med["lag"] - 2) < 1e-9)
    try:
        measure(lambda s: list(s)[:-1])
        ok["planted bad input (output shorter than input) is rejected"] = False
    except ValueError:
        ok["planted bad input (output shorter than input) is rejected"] = True
    for name, r in (("SMA(10)", sma), ("EWMA(.2) delayed 3", lazy), ("DEMA(.2)", dm), ("centred MA", cm)):
        print("  " + report(r, name))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
