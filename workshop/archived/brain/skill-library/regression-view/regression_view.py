"""regression-view - what follows an extreme reading? Regression to the mean, scored (backs regression-view).

    python regression_view.py --selftest
    python regression_view.py <file|series> [--json] [--opt k=1.5] [--opt on=levels|changes]
Extremes are points with |z| >= k (default 1.5). Each one's follow-up is predicted as mean + r * (x - mean), r the
lag-one autocorrelation, and scored against what actually came next, beside the naive 'it persists' prediction.
A level series that wanders like a random walk (lag-one r > 0.9, or sd of changes < 0.6 x sd of levels) is read on its changes instead, since its levels
have no mean to return to; the summary says which.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, mean, report, run_cli, sd, view  # noqa: E402

NAME = "regression-view"


def apply(subject, kind=None, **opts) -> dict:
    k, x = load_subject(subject, kind or ("series" if isinstance(subject, (list, tuple)) else None))
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    if len(x) < 6:
        raise ValueError(f"{NAME} needs >= 6 points, got {len(x)}")
    on = str(opts.get("on", "auto"))
    r_lv = corr(x[:-1], x[1:])
    wander = r_lv > 0.9 or sd(diff(x)) < 0.6 * sd(x)   # stationary noise has sd(diff) ~ 1.2-1.4 x sd(levels)
    if on == "changes" or (on == "auto" and wander):
        x, on = diff(x), "changes"
    else:
        on = "levels"
    thr = float(opts.get("k", 1.5))
    mu, s = mean(x), sd(x)
    if s == 0:
        raise ValueError(f"{NAME}: constant series has no extremes")
    r = corr(x[:-1], x[1:])
    f, err_reg, err_naive = [], [], []
    for i in range(len(x) - 1):
        z = (x[i] - mu) / s
        if abs(z) < thr:
            continue
        pred = mu + r * (x[i] - mu)
        nxt = x[i + 1]
        err_reg.append(abs(nxt - pred))
        err_naive.append(abs(nxt - x[i]))
        shrink = 1 - (nxt - mu) / (x[i] - mu)
        f.append({"what": f"t{i} {on[:-1]} {x[i]:+.3g} (z {z:+.2f}) -> predicted {pred:+.3g}, actual {nxt:+.3g}; "
                          f"realised shrink toward mean {shrink:.0%} (expected {1 - r:.0%})",
                  "t": i, "z": round(z, 3), "x": x[i], "pred": round(pred, 6), "next": nxt, "shrink": round(shrink, 3)})
    if not f:
        return view(NAME, "series", [], f"no point beyond |z| {thr} on {on}; r = {r:+.2f}", on=on, r=round(r, 4), extremes=0)
    mr, mn = mean(err_reg), mean(err_naive)
    win = "regression" if mr < mn else "persistence"
    return view(NAME, "series", f, f"{len(f)} extremes on {on} (|z|>={thr}); lag-1 r {r:+.2f} so expect {1 - r:.0%} "
                f"give-back; mean abs error regression {mr:.3g} vs persistence {mn:.3g} -> {win} wins",
                on=on, r=round(r, 4), extremes=len(f), mae_regression=round(mr, 6), mae_persistence=round(mn, 6), winner=win)


def _selftest() -> bool:
    import random
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: trending price levels are read on changes"] = p["stats"]["on"] == "changes"
    ok["probe: the -6.8 drop at t7 is an extreme and its follow-up is predicted"] = any(
        d["t"] == 7 and d["x"] < -6 for d in p["findings"])
    rng = random.Random("regression-view/selftest")
    y, prev = [], 0.0
    for _ in range(600):
        prev = 0.3 * prev + rng.gauss(0, 1)
        y.append(prev)
    q = apply(y, on="levels")
    ok["planted AR(1) phi=0.3: r recovered within 0.1"] = abs(q["stats"]["r"] - 0.3) < 0.1
    ok["planted AR(1): regression beats persistence after extremes"] = q["stats"]["winner"] == "regression"
    flat = apply([1.0, 1.1, 0.9, 1.0, 1.05, 0.95, 1.0], on="levels", k=3)
    ok["no point beyond |z| 3 -> no extremes, no crash"] = flat["stats"]["extremes"] == 0
    ok["on=changes forces differencing"] = apply([1, 2, 4, 3, 5, 9, 2, 3], on="changes")["stats"]["on"] == "changes"
    for bad in ([1.0, 2.0, 3.0], "Prices rose. Then fell."):
        try:
            apply(bad)
            ok[f"planted bad input {type(bad).__name__} is refused"] = False
        except ValueError:
            ok[f"planted bad input {type(bad).__name__} is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
