"""bokeh - blur the background: partial out every other numeric column from one pair (backs the bokeh skill).

The pair (x, y) stays sharp; all other numeric columns are the background. Each of x and y is regressed (OLS) on the
background and the residuals are correlated: the partial correlation. Then each control is partialled out alone to
name the one that moved the relation most. A relation that dies when the background blurs was the background's.

    python bokeh.py --selftest
    python bokeh.py <items.json|table.csv> [--opt x=sharpe --opt y=turnover] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, load_subject, numeric_columns, report, run_cli, view  # noqa: E402

NAME = "bokeh"
KINDS = {"items", "table"}


def _residuals(y, controls):
    """OLS residuals of y on [1, controls...] by normal equations + Gaussian elimination (local; pov_core has no OLS)."""
    X = [[1.0] + [c[i] for c in controls] for i in range(len(y))]
    k = len(X[0])
    A = [[sum(r[a] * r[b] for r in X) for b in range(k)] + [sum(r[a] * v for r, v in zip(X, y))] for a in range(k)]
    for col in range(k):
        piv = max(range(col, k), key=lambda r: abs(A[r][col]))
        if abs(A[piv][col]) < 1e-12:
            raise ValueError("background columns are collinear; drop one")
        A[col], A[piv] = A[piv], A[col]
        for r in range(k):
            if r != col:
                f = A[r][col] / A[col][col]
                A[r] = [a - f * b for a, b in zip(A[r], A[col])]
    beta = [A[i][k] / A[i][i] for i in range(k)]
    return [v - sum(b * xv for b, xv in zip(beta, row)) for v, row in zip(y, X)]


def apply(subject, kind=None, x=None, y=None, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in KINDS or not rows:
        raise ValueError(f"bokeh reads items or a table, not {kd}")
    cols = numeric_columns(rows)
    x, y = x or (cols[0] if cols else None), y or (cols[1] if len(cols) > 1 else None)
    if x not in cols or y not in cols or x == y:
        raise ValueError(f"need two different numeric columns x, y (numeric: {cols})")
    bg = [c for c in cols if c not in (x, y)]
    if not bg:
        raise ValueError("no background columns to blur; bokeh needs >= 3 numeric columns")
    if len(rows) < len(bg) + 3:
        raise ValueError(f"{len(rows)} rows is too few to partial out {len(bg)} columns")
    col = {c: [float(r[c]) for r in rows] for c in cols}
    raw = corr(col[x], col[y])
    part = corr(_residuals(col[x], [col[c] for c in bg]), _residuals(col[y], [col[c] for c in bg]))
    f = [{"what": f"sharp pair {x} vs {y}: raw r={raw:+.2f}, with the background blurred r={part:+.2f}",
          "raw": round(raw, 4), "partial": round(part, 4)}]
    moves = {}
    for c in bg:
        p1 = corr(_residuals(col[x], [col[c]]), _residuals(col[y], [col[c]]))
        moves[c] = p1 - raw
        f.append({"what": f"blur {c} alone: r {raw:+.2f} -> {p1:+.2f} (moved {p1 - raw:+.2f}); "
                          f"{c} tracks {x} at {corr(col[c], col[x]):+.2f} and {y} at {corr(col[c], col[y]):+.2f}",
                  "control": c, "partial_alone": round(p1, 4)})
    top = max(moves, key=lambda c: abs(moves[c]))
    verdict = ("sign flipped" if raw * part < 0 and abs(part) >= 0.3 else
               "relation dissolves" if abs(part) < 0.5 * abs(raw) else
               "relation sharpens" if abs(part) > abs(raw) + 0.1 else "relation survives")
    return view(NAME, kd, f, f"{x} vs {y}: r {raw:+.2f} -> partial {part:+.2f} once {len(bg)} background column(s) blur "
                f"({verdict}); {top} moved it most", x=x, y=y, raw=round(raw, 4), partial=round(part, 4),
                verdict=verdict, top_control=top, background=bg, n=len(rows))


def _selftest() -> bool:
    import random
    rnd = random.Random("bokeh/selftest")
    ok = {}
    p = apply(PROBES["items"], x="sharpe", y="turnover")
    ok["probe: background is drawdown and partial is a valid correlation"] = (
        p["stats"]["background"] == ["drawdown"] and -1 <= p["stats"]["partial"] <= 1)
    ok["probe: raw r equals pov_core.corr"] = abs(p["stats"]["raw"] - round(corr(
        [r["sharpe"] for r in PROBES["items"]], [r["turnover"] for r in PROBES["items"]]), 4)) < 1e-9
    conf = []
    for i in range(80):
        z, w = rnd.gauss(0, 1), rnd.gauss(0, 1)
        conf.append({"name": f"r{i}", "a": z + rnd.gauss(0, 0.3), "b": z + rnd.gauss(0, 0.3), "z": z, "w": w})
    c = apply(conf, x="a", y="b")
    ok["planted confounder: raw r > 0.8, partial |r| < 0.3, z named"] = (
        c["stats"]["raw"] > 0.8 and abs(c["stats"]["partial"]) < 0.3 and c["stats"]["top_control"] == "z")
    ok["planted confounder verdict is 'relation dissolves'"] = c["stats"]["verdict"] == "relation dissolves"
    sup = []
    for i in range(80):
        z, e = rnd.gauss(0, 1), rnd.gauss(0, 1)
        sup.append({"name": f"s{i}", "a": e + z, "b": e - 2 * z + rnd.gauss(0, 0.2), "z": z})
    s = apply(sup, x="a", y="b")
    ok["planted suppressor: hidden positive link emerges after blurring"] = s["stats"]["partial"] > 0.8 and s["stats"]["raw"] < 0.3
    lin = [{"a": float(i), "b": float(i * i % 7), "z": float(i % 3), "w": 2.0 * i} for i in range(10)]
    try:
        apply(lin, x="b", y="z")
        ok["planted collinear background is refused"] = False
    except ValueError:
        ok["planted collinear background is refused"] = True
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
