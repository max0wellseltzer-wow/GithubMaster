"""macro_lens - profile ONE item on every numeric attribute as a population percentile (backs the macro-lens skill).

A macro lens fills the frame with one subject: instead of one headline number, the item is placed on every attribute
at once (midrank percentile among all items), extremes are flagged, and an atypicality score says how far from the
crowd it sits overall. Default item: the most atypical one.

    python macro_lens.py --selftest
    python macro_lens.py <items.json|table.csv> [--opt item=trend --opt edge=0.2] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, numeric_columns, ranks, report, run_cli, view  # noqa: E402

NAME = "macro-lens"
KINDS = {"items", "table"}


def _profile(rows, cols):
    n = len(rows)
    pct = {c: [(r - 0.5) / n for r in ranks([row[c] for row in rows])] for c in cols}
    return [{c: pct[c][i] for c in cols} for i in range(n)]


def apply(subject, kind=None, item=None, edge=0.2, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in KINDS or not rows:
        raise ValueError(f"macro-lens reads items or a table, not {kd}")
    cols = numeric_columns(rows)
    if not cols or len(rows) < 3:
        raise ValueError("macro-lens needs >= 3 items and >= 1 numeric attribute")
    labels = [label_of(r, i) for i, r in enumerate(rows)]
    prof = _profile(rows, cols)
    atyp = [sum(abs(p[c] - 0.5) for c in cols) * 2 / len(cols) for p in prof]
    if item is None:
        idx = max(range(len(rows)), key=lambda i: atyp[i])
    elif str(item) in labels:
        idx = labels.index(str(item))
    else:
        raise ValueError(f"item {item!r} not found (items: {labels})")
    p, edge = prof[idx], float(edge)
    f, extremes = [], []
    for c in sorted(cols, key=lambda c: -abs(p[c] - 0.5)):
        tag = "top" if p[c] >= 1 - edge else "bottom" if p[c] <= edge else "middle"
        if tag != "middle":
            extremes.append(f"{tag} {c}")
        bar = "#" * round(p[c] * 10)
        f.append({"what": f"{c}={rows[idx][c]:g} sits at the {p[c]:.0%} percentile [{bar:<10}] ({tag})",
                  "attr": c, "pct": round(p[c], 4), "zone": tag})
    spread = max(p.values()) - min(p.values())
    f.append({"what": f"profile spread {spread:.0%}: " + ("mixed - strong on some attributes, weak on others"
                                                           if spread >= 0.5 else "consistent across attributes")})
    order = sorted(range(len(rows)), key=lambda i: -atyp[i])
    return view(NAME, kd, f, f"macro on {labels[idx]}: atypicality {atyp[idx]:.2f} (rank {order.index(idx) + 1} of "
                f"{len(rows)}), extremes: {', '.join(extremes) or 'none'}", item=labels[idx],
                atypicality=round(atyp[idx], 4), extremes=extremes, spread=round(spread, 4),
                percentiles={c: round(v, 4) for c, v in p.items()})


def _selftest() -> bool:
    ok = {}
    t = apply(PROBES["items"], item="trend")
    ok["probe: trend is top on sharpe (90th pct) and bottom on turnover"] = (
        t["stats"]["percentiles"]["sharpe"] == 0.9 and "bottom turnover" in t["stats"]["extremes"])
    ok["probe: percentiles are midranks in (0,1)"] = all(0 < v < 1 for v in t["stats"]["percentiles"].values())
    d = apply(PROBES["items"])
    ok["probe default picks the most atypical item"] = d["stats"]["atypicality"] >= max(
        apply(PROBES["items"], item=r["name"])["stats"]["atypicality"] for r in PROBES["items"])
    pop = [{"name": f"m{i}", "a": float(i), "b": float(i % 3)} for i in range(9)]
    pop.append({"name": "star", "a": 100.0, "b": 50.0})
    s = apply(pop, item="star")
    ok["planted outlier is top on every attribute"] = s["stats"]["extremes"] == ["top a", "top b"] and s["stats"]["spread"] == 0
    ok["planted outlier is the default pick"] = apply(pop)["stats"]["item"] == "star"
    mixed = apply([{"name": "x", "u": 9.0, "v": 0.0}, {"name": "y", "u": 5.0, "v": 5.0}, {"name": "z", "u": 0.0, "v": 9.0}], item="x")
    ok["planted mixed profile has wide spread"] = mixed["stats"]["spread"] >= 0.5
    for bad, why in ((PROBES["series"], "series"), (PROBES["items"], "unknown item")):
        try:
            apply(bad, item="nope") if why == "unknown item" else apply(bad)
            ok[f"planted bad input ({why}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({why}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
