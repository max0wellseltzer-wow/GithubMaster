"""prism - split one aggregate number into its component contributions (backs prism).

    python prism.py --selftest
    python prism.py <items.json|table.csv|series> [--opt col=NAME --opt weight=NAME --opt segments=4] [--json]
Items/table: the aggregate is the column total (or the sum of weight*col); each row's contribution, share, cumulative
share (how many rows make 80%), signed offsets (rows pulling the other way), and the effective number of contributors
1 / sum(share^2). Series: the net move is split into segment contributions plus the gross up and gross down legs.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, label_of, load_subject, numeric_columns, report, run_cli, view  # noqa: E402

NAME = "prism"


def _split(labels, contrib, what):
    total = sum(contrib)
    gross = sum(abs(c) for c in contrib)
    if gross == 0:
        raise ValueError("prism cannot split an aggregate whose parts are all zero")
    order = sorted(range(len(contrib)), key=lambda i: -abs(contrib[i]))
    shares = [abs(contrib[i]) / gross for i in order]
    cum, k80 = 0.0, len(order)
    for j, s in enumerate(shares):
        cum += s
        if cum >= 0.8:
            k80 = j + 1
            break
    eff = 1 / sum(s * s for s in shares)
    sign = 1 if total >= 0 else -1
    f = [{"what": f"{labels[i]}: {contrib[i]:+.4g} = {abs(contrib[i]) / gross:.1%} of gross"
                  + (" (pulls against the total)" if contrib[i] * sign < 0 else ""), "part": labels[i],
          "contribution": round(contrib[i], 6)} for i in order]
    against = [labels[i] for i in order if contrib[i] * sign < 0]
    summ = (f"{what} {total:+.4g} splits into {len(contrib)} parts; {k80} make 80% of the gross, effective contributors "
            f"{eff:.2f}" + (f", {len(against)} pull against it" if against else ""))
    return f, summ, dict(total=round(total, 6), gross=round(gross, 6), parts_for_80pct=k80, effective_parts=round(eff, 3),
                         against=against, top=labels[order[0]])


def apply(subject, kind=None, col=None, weight=None, segments=4, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "series":
        if len(v) < 4:
            raise ValueError("prism needs 4+ points to split a series")
        d = diff(v)
        nseg = max(2, min(int(segments), len(d)))
        bounds = [round(i * len(d) / nseg) for i in range(nseg + 1)]
        labels = [f"bars {bounds[i] + 1}-{bounds[i + 1]}" for i in range(nseg)]
        contrib = [sum(d[bounds[i]:bounds[i + 1]]) for i in range(nseg)]
        f, summ, st = _split(labels, contrib, "net move")
        up, dn = sum(x for x in d if x > 0), sum(x for x in d if x < 0)
        f.append({"what": f"gross up {up:+.4g} vs gross down {dn:+.4g}: the net is {abs(up + dn) / (up - dn):.0%} of the distance travelled"})
        return view(NAME, k, f, summ, gross_up=round(up, 6), gross_down=round(dn, 6), **st)
    if k not in ("items", "table"):
        raise ValueError(f"prism reads items, a table or a series, not {k}")
    cols = numeric_columns(v)
    col = col or (cols[0] if cols else None)
    if col not in cols:
        raise ValueError(f"prism needs a numeric column to split (have {cols})")
    if weight and weight not in cols:
        raise ValueError(f"weight column {weight!r} is not numeric")
    contrib = [it[col] * (it[weight] if weight else 1.0) for it in v]
    f, summ, st = _split([label_of(it, i) for i, it in enumerate(v)], contrib, f"total {weight + '*' if weight else ''}{col}")
    return view(NAME, k, f, summ, column=col, **st)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"])
    ok["probe items: sharpe total 3.3 split, 'trend' is the top part"] = abs(p["stats"]["total"] - 3.3) < 1e-9 and p["stats"]["top"] == "trend"
    ok["probe items: contributions add back to the total"] = abs(sum(x["contribution"] for x in p["findings"]) - 3.3) < 1e-9
    s = apply(PROBES["series"])
    ok["probe series: segment contributions add to the net move 9.8"] = abs(s["stats"]["total"] - 9.8) < 1e-9 and s["stats"]["gross_down"] < 0
    planted = [{"name": "whale", "pnl": 90.0}, {"name": "x", "pnl": 5.0}, {"name": "y", "pnl": 5.0}, {"name": "drag", "pnl": -10.0}]
    w = apply(planted)
    ok["planted whale: one part makes 80% and 'drag' pulls against the total"] = (
        w["stats"]["parts_for_80pct"] == 1 and w["stats"]["against"] == ["drag"] and w["stats"]["effective_parts"] < 1.6)
    ok["weight*col aggregate (turnover*sharpe) is used when asked"] = abs(apply(PROBES["items"], weight="turnover")["stats"]["total"]
                                                                       - sum(i["sharpe"] * i["turnover"] for i in PROBES["items"])) < 1e-9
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
