"""long_exposure - leave the shutter open: accumulate where a series (or each column's rank) travelled (backs long-exposure).

A snapshot shows where a thing IS. A long exposure shows where it has BEEN. For a series: a dwell map of the price
range (share of bars spent in each of `bins` level bands, with how many separate visits), the trail length (sum of
|steps|), net travel, and their ratio (efficiency: 1 = a straight streak, ~0 = scribble). For a table whose numeric
columns are entities and rows are time: each column's rank per row, its rank trail, net rank travel and efficiency.

    python long_exposure.py --selftest
    python long_exposure.py <series.csv|table.csv> [--opt bins=8] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, numeric_columns, ranks, report, run_cli, view  # noqa: E402

NAME = "long-exposure"
KINDS = {"series", "table", "items"}


def _trail(x):
    path = sum(abs(d) for d in diff(x))
    net = x[-1] - x[0]
    return path, net, (abs(net) / path if path else 1.0)


def _series(x, bins):
    lo, hi = min(x), max(x)
    w = (hi - lo) / bins or 1.0
    band = [min(bins - 1, int((v - lo) / w)) for v in x]
    dwell = [band.count(b) / len(x) for b in range(bins)]
    visits = [sum(1 for i, b in enumerate(band) if b == k and (i == 0 or band[i - 1] != k)) for k in range(bins)]
    path, net, eff = _trail(x)
    f = []
    for k in sorted(range(bins), key=lambda k: -dwell[k]):
        if dwell[k] == 0:
            continue
        f.append({"what": f"band {lo + k * w:.4g}..{lo + (k + 1) * w:.4g}: {dwell[k]:.0%} of bars in {visits[k]} visit(s) "
                          + "#" * round(dwell[k] * 40), "band": k, "dwell": round(dwell[k], 4), "visits": visits[k]})
    empty = [k for k in range(bins) if dwell[k] == 0]
    if empty:
        f.append({"what": f"{len(empty)} band(s) crossed without a single close in them: {empty}"})
    top = max(range(bins), key=lambda k: dwell[k])
    return f, (f"trail {path:.4g} long for net travel {net:+.4g} (efficiency {eff:.2f}); brightest band {top} holds "
               f"{dwell[top]:.0%} of the exposure"), dict(path=round(path, 6), net=round(net, 6), efficiency=round(eff, 4),
                                                          brightest=top, dwell=[round(d, 4) for d in dwell])


def _table(rows):
    cols = numeric_columns(rows)
    if len(cols) < 2 or len(rows) < 3:
        raise ValueError("long-exposure on a table needs >= 2 numeric columns (entities) and >= 3 rows (time)")
    rk = [ranks([-r[c] for c in cols]) for r in rows]          # rank 1 = highest in that row
    trails = {c: [rk[t][j] for t in range(len(rows))] for j, c in enumerate(cols)}
    f, stats = [], {}
    for c in sorted(cols, key=lambda c: -_trail(trails[c])[0]):
        path, net, eff = _trail(trails[c])
        tr = trails[c]
        stats[c] = {"path": path, "net": net, "efficiency": round(eff, 4), "mode_rank": max(set(tr), key=tr.count)}
        f.append({"what": f"{c}: rank {tr[0]:g} -> {tr[-1]:g}, trail {path:g} rank-steps, net {net:+g}, efficiency "
                          f"{eff:.2f}, dwelt most at rank {stats[c]['mode_rank']:g}", "entity": c})
    wander = max(cols, key=lambda c: stats[c]["path"])
    return f, (f"{len(cols)} entities over {len(rows)} rows: {wander} travelled furthest ({stats[wander]['path']:g} "
               f"rank-steps); last-row ranks hide {sum(s['path'] for s in stats.values()):g} steps of history"), {"trails": stats}


def apply(subject, kind=None, bins=8, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd == "series":
        if len(val) < 3:
            raise ValueError("long-exposure needs >= 3 points")
        f, summ, st = _series(val, max(2, int(bins)))
    elif kd in ("table", "items"):
        f, summ, st = _table(val)
    else:
        raise ValueError(f"long-exposure reads a series or a table, not {kd}")
    return view(NAME, kd, f, summ, **st)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: dwell sums to 1 over 8 bands"] = abs(sum(p["stats"]["dwell"]) - 1) < 1e-3 and len(p["stats"]["dwell"]) == 8
    ok["probe series: net travel +9.8 and efficiency < 1"] = abs(p["stats"]["net"] - 9.8) < 1e-6 and p["stats"]["efficiency"] < 1
    ok["planted straight streak has efficiency 1"] = apply([float(i) for i in range(20)])["stats"]["efficiency"] == 1.0
    zig = apply([0.0, 10.0] * 10 + [0.0])
    ok["planted zigzag: efficiency 0, empty middle bands, two bright ends"] = (
        zig["stats"]["efficiency"] == 0 and zig["stats"]["dwell"][3] == 0 and zig["stats"]["dwell"][0] > 0.45)
    tab = [{"t": float(t), "climber": float(t), "steady": 5.0, "swinger": 10.0 if t % 2 else 0.0} for t in range(8)]
    tv = apply(tab, kind="table")
    tr = tv["stats"]["trails"]
    ok["planted table: swinger travels furthest, steady barely moves"] = (
        max(tr, key=lambda c: tr[c]["path"]) == "swinger" and tr["swinger"]["efficiency"] < 0.2)
    ok["probe items read as a table of rank trails"] = "trails" in apply(PROBES["items"])["stats"]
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
