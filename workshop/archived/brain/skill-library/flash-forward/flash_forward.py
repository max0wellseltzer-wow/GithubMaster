"""flash-forward - extrapolate a trend to a horizon and flag where it becomes absurd (backs the flash-forward skill).

Fits two trends to the series - LINEAR (least squares on time) and EXPONENTIAL (least squares on log values, only
if every value is positive) - and runs each forward step by step to `horizon` steps past the end (default 5x the
history). A projection turns ABSURD at the first step where it goes negative although the history never did,
leaves the observed band by more than `k` times the observed range (default 3), or crosses an explicit `cap`.
The report gives the step and value where each story breaks. Extrapolation is the point here, not a forecast.

    python flash_forward.py users.csv --opt horizon=365 --opt cap=8e9
    python flash_forward.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, mean  # noqa: E402

KINDS = {"series"}


def fit(ts, ys):
    mt, my = mean(ts), mean(ys)
    den = sum((t - mt) ** 2 for t in ts)
    b = 0.0 if den == 0 else sum((t - mt) * (y - my) for t, y in zip(ts, ys)) / den
    return my - b * mt, b


def first_absurd(f, n, horizon, lo, hi, positive, cap):
    for s in range(1, horizon + 1):
        v = f(n - 1 + s)
        if positive and v < 0:
            return s, v, "goes negative"
        if cap is not None and v > cap:
            return s, v, f"crosses the cap {cap:g}"
        if v > hi or v < lo:
            return s, v, "leaves the observed band by more than k ranges"
    return None


def apply(subject, kind=None, horizon=None, k=3, cap=None, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"flash-forward reads a series, not {kind}")
    if len(x) < 4:
        raise ValueError("flash-forward needs at least 4 points")
    n = len(x)
    horizon = int(horizon) if horizon else 5 * n
    ts = list(range(n))
    rng = max(x) - min(x) or abs(x[0]) or 1.0
    lo, hi = min(x) - float(k) * rng, max(x) + float(k) * rng
    positive = min(x) > 0
    cap = float(cap) if cap is not None else None
    models = {}
    a, b = fit(ts, x)
    models["linear"] = (lambda t, a=a, b=b: a + b * t, f"{b:+.4g}/step")
    if positive:
        la, lb = fit(ts, [math.log(v) for v in x])
        models["exponential"] = (lambda t, la=la, lb=lb: math.exp(min(700.0, la + lb * t)),
                                 f"{math.expm1(lb):+.3%}/step")
    findings, breaks = [], {}
    for name, (f, rate) in models.items():
        hit = first_absurd(f, n, horizon, lo, hi, positive, cap)
        end = f(n - 1 + horizon)
        if hit:
            s, v, why = hit
            breaks[name] = s
            findings.append({"what": f"{name.upper()} ({rate}) {why} at step +{s} (value {v:.4g}); "
                                     f"at +{horizon} it would read {end:.4g}", "model": name, "absurd_at": s})
        else:
            findings.append({"what": f"{name.upper()} ({rate}) stays plausible to +{horizon} (ends {end:.4g})",
                             "model": name, "absurd_at": None})
    first = min(breaks.values()) if breaks else None
    summary = (f"history {n} steps, band [{lo:.4g}, {hi:.4g}]: " +
               (f"the trend story breaks {first} step(s) ahead ({first / n:.1f}x the history length)" if first
                else f"no projection turns absurd within {horizon} steps"))
    return view("flash-forward", kind, findings, summary, horizon=horizon, absurd_at=first,
                breaks=breaks, slope=round(b, 6))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: both linear and exponential fitted on a positive series"] = len(v["findings"]) == 2
    ok["probe: slope is positive"] = v["stats"]["slope"] > 0
    dec = [100.0 - 2 * t for t in range(20)]
    p = apply(dec, horizon=100, k=10)
    ok["planted 100-2t: linear goes negative at step +32 (t=51)"] = p["stats"]["breaks"].get("linear") == 32
    ok["planted 100-2t: exponential never goes negative"] = "exponential" not in p["stats"]["breaks"]
    g = apply([1.0 * 1.1 ** t for t in range(20)], cap=100.0, k=1000)
    ok["planted 10% growth from 1: crosses cap 100 at t=49, step +30"] = g["stats"]["breaks"].get("exponential") == 30
    ok["fit recovers a line exactly"] = fit([0, 1, 2], [1.0, 3.0, 5.0]) == (1.0, 2.0)
    try:
        apply("words, not numbers")
        ok["planted bad input (text) refused"] = False
    except ValueError:
        ok["planted bad input (text) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("flash-forward", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
