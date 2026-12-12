"""dutch-angle - tilt inputs by a constant bias and check whether outputs respond in proportion (backs dutch-angle).

    python dutch_angle.py --selftest
    python dutch_angle.py <series|items.json> [--opt shift=50 --opt scale=2 --opt x=COL --opt y=COL] [--json]
Series: twelve summary statistics are recomputed on x + shift and on x * scale. Each is classed per tilt as
'moves with it' (shift: S + shift / scale: S * scale), 'invariant' (S unchanged) or 'DISTORTED' (any other response,
with the factor). Percent and ratio metrics usually distort under a shift - they are not offset-safe.
Items: fit y = a + b*x; proportional means a ~ 0 (elasticity ~ 1). Report the elasticity and the rows whose
response to a +shift tilt of x departs most from proportional.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, label_of, load_subject, mad, mean, median, numeric_columns, report, run_cli, sd, slope, view  # noqa: E402

NAME = "dutch-angle"


def stats(x):
    d = diff(x)
    out = {"mean": mean(x), "median": median(x), "sd": sd(x), "mad": mad(x), "net move": x[-1] - x[0], "slope": slope(x),
           "range": max(x) - min(x)}
    if min(x) > 0:
        r = [b / a - 1 for a, b in zip(x, x[1:])]
        peak, dd = x[0], 0.0
        for v in x:
            peak = max(peak, v)
            dd = max(dd, 1 - v / peak)
        out.update({"pct return": x[-1] / x[0] - 1, "mean pct step": mean(r), "sharpe of steps": mean(r) / sd(r) if sd(r) else 0.0,
                    "max drawdown pct": dd, "coef of variation": sd(x) / mean(x)})
    if sd(d):
        out["step z of last"] = (d[-1] - mean(d)) / sd(d)
    return out


def _classify(base, tilted, op, amount):
    tol = lambda a, b: abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))  # noqa: E731
    if tol(tilted, base):
        return "invariant"
    if tol(tilted, op(base, amount)):
        return "moves with it"
    return f"DISTORTED x{tilted / base:.3g}" if base else "DISTORTED"


def _series(x, shift, scale):
    if len(x) < 4:
        raise ValueError("dutch-angle needs 4+ points")
    shift = float(shift) if shift is not None else 0.5 * (abs(mean(x)) or 1.0)
    s0, s1, s2 = stats(x), stats([v + shift for v in x]), stats([v * scale for v in x])
    f, bad = [], []
    for k in s0:
        if k not in s1 or k not in s2:
            continue
        c1 = _classify(s0[k], s1[k], lambda a, b: a + b, shift) if k in ("mean", "median") else \
            ("invariant" if abs(s1[k] - s0[k]) <= 1e-9 * max(1, abs(s0[k])) else f"DISTORTED x{s1[k] / s0[k]:.3g}" if s0[k] else "DISTORTED")
        c2 = _classify(s0[k], s2[k], lambda a, b: a * b, scale)
        f.append({"what": f"{k}: {s0[k]:.4g} | +{shift:g} shift -> {s1[k]:.4g} ({c1}) | x{scale:g} scale -> {s2[k]:.4g} ({c2})", "stat": k})
        if c1.startswith("DISTORTED") or c2.startswith("DISTORTED"):
            bad.append(k)
    f.sort(key=lambda r: r["stat"] not in bad)
    return view(NAME, "series", f, f"{len(bad)} of {len(f)} statistics distort under a constant tilt: {', '.join(bad) or 'none'}",
                distorted=bad, shift=shift, scale=scale)


def _items(items, xk, yk, shift):
    cols = numeric_columns(items)
    xk, yk = xk or (cols[0] if cols else None), yk or (cols[1] if len(cols) > 1 else None)
    if xk not in cols or yk not in cols or len(items) < 3:
        raise ValueError("dutch-angle items need 3+ rows and two numeric columns x, y")
    xs, ys = [it[xk] for it in items], [it[yk] for it in items]
    b = slope(ys, xs)
    a = mean(ys) - b * mean(xs)
    el = b * mean(xs) / mean(ys) if mean(ys) else float("nan")
    shift = float(shift) if shift is not None else 0.1 * (abs(mean(xs)) or 1.0)
    rows = []
    for i, it in enumerate(items):
        got = b * shift
        prop = ys[i] * shift / xs[i] if xs[i] else float("inf")
        rows.append({"what": f"{label_of(it, i)}: +{shift:.3g} {xk} -> {yk} {got:+.3g} (proportional would be {prop:+.3g})",
                     "gap": abs(got - prop)})
    rows.sort(key=lambda r: -r["gap"])
    verdict = "proportional" if abs(el - 1) < 0.1 else "over-responsive" if el > 1 else "under-responsive or offset"
    return view(NAME, "items", rows, f"{yk} = {a:.3g} + {b:.3g} * {xk}; elasticity {el:.2f} ({verdict})",
                elasticity=round(el, 4), intercept=round(a, 6), verdict=verdict)


def apply(subject, kind=None, shift=None, scale=2.0, x=None, y=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "series":
        return _series(v, shift, float(scale))
    if k in ("items", "table"):
        return _items(v, x, y, shift)
    raise ValueError(f"dutch-angle reads a series or items, not {k}")


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: percent metrics distort under a +shift; sd/mad/net do not"] = (
        {"pct return", "sharpe of steps", "max drawdown pct"} <= set(p["stats"]["distorted"]) and not {"sd", "mad", "net move"} & set(p["stats"]["distorted"]))
    ok["probe series: mean moves with the shift (not distorted)"] = "mean" not in p["stats"]["distorted"]
    neg = apply([-1.0, 2.0, -3.0, 4.0, 0.5])
    ok["series with non-positive values: percent metrics are skipped, nothing distorts"] = neg["stats"]["distorted"] == []
    prop = [{"name": str(i), "x": float(i), "y": 3.0 * i} for i in range(1, 6)]
    ok["planted y = 3x: elasticity 1, proportional"] = apply(prop)["stats"]["verdict"] == "proportional"
    off = [{"name": str(i), "x": float(i), "y": 100.0 + 0.5 * i} for i in range(1, 6)]
    o = apply(off)
    ok["planted y = 100 + 0.5x: elasticity far below 1 (offset)"] = o["stats"]["elasticity"] < 0.1 and o["stats"]["verdict"].startswith("under")
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
