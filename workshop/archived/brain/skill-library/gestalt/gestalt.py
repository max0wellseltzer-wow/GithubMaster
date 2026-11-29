"""gestalt - the wholes that emerge under the grouping laws proximity, similarity and continuity (backs gestalt).

    python gestalt.py --selftest
    python gestalt.py <items.json|series file> [--json]
items (numeric columns z-scored):
  proximity   single-link groups: items closer than 1.5x the median nearest-neighbour distance join
  similarity  items with the same above/below-mean sign profile across the columns
  continuity  items along the composite (mean z) order, broken where a gap exceeds 1.5x the median gap
series:
  proximity   value bands - sorted values broken at gaps over 3x the median gap
  similarity  bars grouped by move direction (up / down / flat within 0.1 sd of the diffs)
  continuity  maximal runs of bars moving the same way (the strokes of the line)
Then the WHOLES: item pairs grouped together under at least two laws (items), or the longest strokes (series).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, label_of, load_subject, median, numeric_columns, report, run_cli, sd, view, zscores  # noqa: E402

NAME = "gestalt"


def _split_sorted(order, vals, factor):
    gaps = [vals[b] - vals[a] for a, b in zip(order, order[1:])]
    if not gaps:
        return [list(order)]
    cut = factor * (median(gaps) or 1e-12)
    groups, cur = [], [order[0]]
    for g, nxt in zip(gaps, order[1:]):
        if g > cut:
            groups.append(cur)
            cur = []
        cur.append(nxt)
    return groups + [cur]


def _items(items):
    cols = numeric_columns(items)
    if not cols:
        raise ValueError(f"{NAME} needs items with numeric columns")
    n = len(items)
    Z = list(zip(*[zscores([float(it[c]) for it in items]) for c in cols]))
    names = [label_of(it, i) for i, it in enumerate(items)]
    dist = lambda a, b: math.sqrt(sum((x - y) ** 2 for x, y in zip(Z[a], Z[b])))
    nn = [min(dist(i, j) for j in range(n) if j != i) for i in range(n)]
    thr = 1.5 * median(nn)
    parent = list(range(n))
    find = lambda i: i if parent[i] == i else find(parent[i])
    for i in range(n):
        for j in range(i + 1, n):
            if dist(i, j) <= thr:
                parent[find(i)] = find(j)
    laws = {"proximity": {}, "similarity": {}}
    for i in range(n):
        laws["proximity"].setdefault(find(i), []).append(i)
        laws["similarity"].setdefault("".join("+" if v >= 0 else "-" for v in Z[i]), []).append(i)
    comp = [sum(z) / len(z) for z in Z]
    order = sorted(range(n), key=lambda i: comp[i])
    groups = {law: list(g.values()) for law, g in laws.items()}
    groups["continuity"] = _split_sorted(order, comp, 1.5)
    f = []
    for law, gs in groups.items():
        for g in gs:
            if len(g) > 1:
                f.append({"what": f"{law}: {' + '.join(names[i] for i in g)} read as one group", "law": law,
                          "members": [names[i] for i in g]})
    together = {}
    for law, gs in groups.items():
        for g in gs:
            for a in g:
                for b in g:
                    if a < b:
                        together.setdefault((a, b), set()).add(law)
    wholes = [(names[a], names[b], sorted(l)) for (a, b), l in together.items() if len(l) >= 2]
    for a, b, l in wholes:
        f.append({"what": f"WHOLE: {a} and {b} hold together under {len(l)} laws ({', '.join(l)})", "law": "whole", "members": [a, b]})
    loners = [names[i] for i in range(n) if not any(i in g and len(g) > 1 for gs in groups.values() for g in gs)]
    return f, f"{len(wholes)} strong wholes across {n} items on {len(cols)} columns" + (f"; loners: {', '.join(loners)}" if loners else ""), {"loners": loners}


def _series(x):
    if len(x) < 4:
        raise ValueError(f"{NAME} needs >= 4 points")
    order = sorted(range(len(x)), key=lambda i: x[i])
    bands = [g for g in _split_sorted(order, x, 3.0)]
    d = diff(x)
    eps = 0.1 * (sd(d) or 1.0)
    dirs = ["up" if v > eps else "down" if v < -eps else "flat" for v in d]
    f = [{"what": f"proximity: value band {min(x[i] for i in g):g}..{max(x[i] for i in g):g} holds {len(g)} bars", "law": "proximity"}
         for g in bands]
    for k in ("up", "down", "flat"):
        if k in dirs:
            f.append({"what": f"similarity: {dirs.count(k)} '{k}' moves group together", "law": "similarity"})
    runs, s = [], 0
    for i in range(1, len(dirs) + 1):
        if i == len(dirs) or dirs[i] != dirs[s]:
            runs.append((s, i, dirs[s]))
            s = i
    for a, b, k in sorted(runs, key=lambda r: -(r[1] - r[0]))[:5]:
        f.append({"what": f"continuity: stroke {k} from bar {a} to {b} ({b - a} moves, {x[a]:g} -> {x[b]:g})", "law": "continuity"})
    longest = max(runs, key=lambda r: r[1] - r[0])
    return f, f"{len(bands)} value bands, {len(runs)} strokes; the longest whole is a {longest[2]} stroke of {longest[1] - longest[0]} moves", {"bands": len(bands), "strokes": len(runs)}


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k in ("items", "table"):
        f, summ, st = _items(val)
    elif k == "series":
        f, summ, st = _series(val)
    else:
        raise ValueError(f"{NAME} reads items or a series, not {k}")
    return view(NAME, k, f, summ, **st)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"])
    ok["probe items: groups formed and pm-calibration stands apart in proximity"] = (
        any(d["law"] == "proximity" for d in p["findings"])
        and not any(d["law"] == "proximity" and "pm-calibration" in d["members"] for d in p["findings"]))
    s = apply(PROBES["series"])
    ok["probe series: the crash is one down stroke from bar 7 to 9 and the recovery the longest up stroke"] = (
        any("stroke down from bar 7 to 9" in d["what"] for d in s["findings"])
        and "up stroke of 4" in s["summary"])
    planted = [{"name": n, "a": a, "b": b} for n, a, b in
               [("x1", 1, 1), ("x2", 1.1, 0.9), ("x3", 0.9, 1.1), ("y1", 9, 9), ("y2", 9.2, 8.9), ("odd", 5, -20)]]
    q = apply(planted)
    whole_pairs = {tuple(sorted(d["members"])) for d in q["findings"] if d["law"] == "whole"}
    ok["planted two clusters: x1/x2 and y1/y2 are wholes, never x-with-y"] = (
        ("x1", "x2") in whole_pairs and ("y1", "y2") in whole_pairs and not any(a[0] != b[0] for a, b in whole_pairs))
    ok["planted outlier 'odd' is a loner"] = "odd" in q["stats"]["loners"]
    t = apply([1, 2, 3, 4, 5, 6, 5, 4, 3])
    ok["planted rise-then-fall series has an up stroke of 5 and a down stroke of 3"] = (
        any("stroke up from bar 0 to 5" in d["what"] for d in t["findings"]) and t["stats"]["strokes"] == 2)
    try:
        apply("just some words here", kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
