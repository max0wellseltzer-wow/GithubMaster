"""deep-time - how much of history the current window covers and how many regimes came before (backs deep-time).

The current window is the last `window` bars (default a tenth of the series, at least 5). The lens splits the FULL
history's step changes into regimes by binary segmentation on a Gaussian mean+variance cost (penalty 4 ln n,
minimum regime length max(5, n/20)), then places the window: its share of history, the regimes that ended before
it began, whether it sits inside one regime, and how its step mean and volatility compare with the whole record.
A window that sees one calm regime of many is judging the climate from one afternoon. Segmentation finds level
and volatility shifts in steps, not every kind of regime.

    python deep_time.py prices.csv --opt window=60
    python deep_time.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, diff, mean, sd  # noqa: E402

KINDS = {"series"}


def _prefix(d):
    s1, s2 = [0.0], [0.0]
    for v in d:
        s1.append(s1[-1] + v)
        s2.append(s2[-1] + v * v)
    return s1, s2


def _cost(p, a, b):
    """Gaussian mean+variance cost of d[a:b] in O(1) from prefix sums p."""
    n = b - a
    m = (p[0][b] - p[0][a]) / n
    var = (p[1][b] - p[1][a]) / n - m * m
    return n * math.log(max(var, 1e-12))


def segment(d, lo, hi, min_len, pen, out, p=None):
    p = p or _prefix(d)
    if hi - lo < 2 * min_len:
        out.append((lo, hi))
        return
    whole = _cost(p, lo, hi)
    best, at = 0.0, None
    for k in range(lo + min_len, hi - min_len + 1):
        gain = whole - _cost(p, lo, k) - _cost(p, k, hi)
        if gain > best:
            best, at = gain, k
    if at is None or best < pen:
        out.append((lo, hi))
        return
    segment(d, lo, at, min_len, pen, out, p)
    segment(d, at, hi, min_len, pen, out, p)


def apply(subject, kind=None, window=None, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"deep-time reads a series, not {kind}")
    if len(x) < 12:
        raise ValueError("deep-time needs at least 12 points")
    scale = "levels"
    if min(x) > 0 and max(x) / min(x) > 2:             # a price that multiplied: segment its log steps
        x, scale = [math.log(v) for v in x], "log"
    d = diff(x)
    n = len(d)
    w = int(window) if window else max(5, len(x) // 10)
    if not 2 <= w < len(x):
        raise ValueError(f"window {w} must be between 2 and the series length {len(x)}")
    regs = []
    segment(d, 0, n, max(5, n // 20), 4 * math.log(n), regs)
    regs.sort()
    start = n - (w - 1)                                   # first step inside the window
    before = [r for r in regs if r[1] <= start]
    inside = [r for r in regs if r[1] > start]
    wd = d[start:]
    ws, fs = sd(wd), sd(d)
    findings = []
    for i, (a, b) in enumerate(regs, 1):
        seg = d[a:b]
        tag = "WINDOW" if (a, b) in inside else "before"
        findings.append({"what": f"regime {i} [{tag}] bars {a}-{b}: step mean {mean(seg):+.3g}, step sd {sd(seg):.3g}, "
                                 f"{(b - a) / n:.0%} of history", "regime": i, "where": tag})
    like = sum(1 for a, b in before if ws and 0.67 <= sd(d[a:b]) / ws <= 1.5)
    findings.insert(0, {"what": f"WINDOW last {w} bars = {w / len(x):.1%} of {len(x)}; it spans {len(inside)} regime(s); "
                                f"{len(before)} regime(s) came before, {like} of them with similar volatility; "
                                f"window sd {ws:.3g} vs full {fs:.3g} (x{ws / fs if fs else float('nan'):.2f})",
                        "regime": 0, "where": "window"})
    summary = (f"the window sees {w / len(x):.1%} of history and {len(inside)} of {len(regs)} regime(s); "
               f"{len(before)} earlier regime(s) it never saw" + (
                   f"; its volatility is x{ws / fs:.2f} the long-run level" if fs else ""))
    return view("deep-time", kind, findings, summary, coverage=round(w / len(x), 4), regimes=len(regs),
                before=len(before), window_regimes=len(inside), vol_ratio=round(ws / fs, 4) if fs else None,
                scale=scale)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: window 5 of 24 bars = 20.8% coverage"] = v["stats"]["coverage"] == round(5 / 24, 4)
    ok["probe: at least one regime, window inside >= 1"] = v["stats"]["regimes"] >= 1 and v["stats"]["window_regimes"] >= 1
    rng = random.Random("deep-time/selftest")
    lvl, xs = 100.0, []
    for sdv in (1.0, 4.0, 1.0):
        for _ in range(150):
            lvl += rng.gauss(0, sdv)
            xs.append(lvl)
    p = apply(xs, window=50)
    ok["planted 3 volatility regimes are found"] = p["stats"]["regimes"] == 3
    ok["planted: window sits in the last calm regime with 2 before it"] = (
        p["stats"]["window_regimes"] == 1 and p["stats"]["before"] == 2)
    ok["planted: calm window has volatility below the long run"] = p["stats"]["vol_ratio"] < 1
    q = apply([100 + rng.gauss(0, 1) for _ in range(200)], window=20)
    ok["planted stationary noise stays one regime"] = q["stats"]["regimes"] == 1
    try:
        apply(PROBES["series"], window=100)
        ok["planted bad input (window longer than history) refused"] = False
    except ValueError:
        ok["planted bad input (window longer than history) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("deep-time", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
