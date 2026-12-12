"""dial-sweep - classify the shape of a parameter sweep's response curve (backs the dial-sweep skill).

A sweep is a response y at increasing settings x of one knob (a series = y at x = 0..n-1, or items with an x and a y
column, sorted by x). The curve is smoothed with a centred 3-point mean; significant steps (> 5% of the range) are
kept and their sign changes counted. Shape: FLAT, RISING / FALLING, PLATEAU (saturating: >= 80% of the move done in
the first half), PEAK / VALLEY (interior extreme >= 10% of the range beyond both ends) or JAGGED (>= 3 turns).
Also: the best setting, whether it sits on the sweep's edge (the true optimum may be outside), and the near-best
plateau (contiguous settings within 10% of the range of the best) - a wide plateau is a robust choice.

    python dial_sweep.py sweep.csv            # last column = response
    python dial_sweep.py sweep.json --opt x=lookback --opt y=sharpe
    python dial_sweep.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, numeric_columns  # noqa: E402

KINDS = {"series", "items", "table"}


def _curve(kind, value, opts):
    if kind == "series":
        start, step = float(opts.get("start", 0)), float(opts.get("step", 1))
        return [start + i * step for i in range(len(value))], list(value)
    cols = numeric_columns(value)
    xc, yc = opts.get("x") or (cols[0] if cols else None), opts.get("y") or (cols[1] if len(cols) > 1 else None)
    if not xc or not yc or xc not in cols or yc not in cols:
        raise ValueError(f"dial-sweep needs numeric x and y columns (have {cols}); pass --opt x=.. --opt y=..")
    pts = sorted((float(r[xc]), float(r[yc])) for r in value)
    return [p[0] for p in pts], [p[1] for p in pts]


def classify(y):
    n, lo, hi = len(y), min(y), max(y)
    R = hi - lo
    if R <= 1e-12 * max(1.0, abs(hi)):
        return "FLAT", 0
    sm = [sum(y[max(0, i - 1):i + 2]) / len(y[max(0, i - 1):i + 2]) for i in range(n)]
    steps = [b - a for a, b in zip(sm, sm[1:]) if abs(b - a) > 0.05 * R]
    turns = sum((a > 0) != (b > 0) for a, b in zip(steps, steps[1:]))
    ib, iw = y.index(hi), y.index(lo)
    if turns >= 3:
        return "JAGGED", turns
    if 0 < ib < n - 1 and hi - max(y[0], y[-1]) >= 0.1 * R:
        return "PEAK", turns
    if 0 < iw < n - 1 and min(y[0], y[-1]) - lo >= 0.1 * R:
        return "VALLEY", turns
    move = y[-1] - y[0]
    half = y[n // 2] - y[0]
    if move and half / move >= 0.8:
        return "PLATEAU", turns
    return ("RISING" if move > 0 else "FALLING"), turns


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"dial-sweep reads {sorted(KINDS)}, not {kind}")
    x, y = _curve(kind, value, opts)
    if len(y) < 4:
        raise ValueError("dial-sweep needs >= 4 sweep points")
    shape, turns = classify(y)
    want_min = str(opts.get("goal", "max")) == "min"
    best = (min if want_min else max)(range(len(y)), key=lambda i: y[i])
    R = max(y) - min(y)
    near = lambda i: (y[i] <= y[best] + 0.1 * R) if want_min else (y[i] >= y[best] - 0.1 * R)
    a = b = best
    while a > 0 and near(a - 1):
        a -= 1
    while b < len(y) - 1 and near(b + 1):
        b += 1
    edge = best in (0, len(y) - 1)
    width = (b - a + 1) / len(y)
    f = [{"what": f"shape {shape}: {turns} turn(s) in the smoothed curve over {len(y)} settings, range {R:.4g}",
          "shape": shape, "turns": turns},
         {"what": f"best setting x={x[best]:g} gives y={y[best]:.4g}" + ("  ON THE EDGE - the optimum may lie outside "
          "the swept range" if edge else "  (interior)"), "x": x[best], "y": y[best], "edge": edge},
         {"what": f"near-best plateau x={x[a]:g}..{x[b]:g} ({b - a + 1} settings, {width:.0%} of the sweep) - "
                  + ("a wide plateau: the choice is robust" if width >= 0.3 else "a narrow spike: the pick is fragile"),
          "plateau": [x[a], x[b]], "width": round(width, 3)}]
    for i in range(1, len(y) - 1):
        if (y[i] > y[i - 1] and y[i] > y[i + 1]) or (y[i] < y[i - 1] and y[i] < y[i + 1]):
            f.append({"what": f"local {'max' if y[i] > y[i - 1] else 'min'} at x={x[i]:g} (y={y[i]:.4g})", "x": x[i]})
    summary = f"{shape} response; best x={x[best]:g}{' (edge)' if edge else ''}; near-best plateau {width:.0%} wide"
    return view("dial-sweep", kind, f, summary, shape=shape, best_x=x[best], edge=edge, plateau_width=round(width, 3))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe series: best at x=22 (110.2), one step inside the edge"] = (not v["stats"]["edge"]
                                                                          and v["stats"]["best_x"] == 22)
    pk = apply([-(i - 6) ** 2 for i in range(13)])
    ok["planted peak at x=6 is PEAK with an interior best"] = pk["stats"]["shape"] == "PEAK" and pk["stats"]["best_x"] == 6
    ok["planted saturating curve is PLATEAU"] = apply([1 - 0.5 ** i for i in range(12)])["stats"]["shape"] == "PLATEAU"
    ok["planted straight line is RISING; reversed is FALLING"] = (apply(list(range(10)))["stats"]["shape"] == "RISING"
                                                               and apply(list(range(10, 0, -1)))["stats"]["shape"] == "FALLING")
    ok["planted zigzag is JAGGED and a constant is FLAT"] = (apply([0, 5, 0, 5, 0, 5, 0, 5])["stats"]["shape"] == "JAGGED"
                                                             and apply([2.0] * 8)["stats"]["shape"] == "FLAT")
    it = [{"lookback": lb, "sharpe": s} for lb, s in [(50, 0.9), (10, 0.2), (30, 1.0), (20, 0.6), (40, 0.95)]]
    vi = apply(it, x="lookback", y="sharpe")
    ok["items sorted by x; plateau within 0.08 of best is 30..40"] = (vi["stats"]["best_x"] == 30
                                                                      and vi["findings"][2]["plateau"] == [30.0, 40.0])
    bad = 0
    for b in (PROBES["text"], [1.0, 2.0, 3.0]):
        try:
            apply(b)
        except ValueError:
            bad += 1
    ok["planted bad input (text, 3-point sweep) refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli("dial-sweep", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
