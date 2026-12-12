"""cartogram - resize items by an importance weight instead of one-per-item count (backs the cartogram skill).

A count map gives every item (or every group, by its number of rows) the same area per row. A cartogram gives each
region the area of its weight. If the rows have a repeated text column (sector, venue, lane) the regions are those
groups; otherwise each item is a region. For each weight column (numeric, no negatives) the lens reports the
total-variation gap between count shares and weight shares (0 = same map, 1 = disjoint), the most inflated and most
shrunken region (weight share / count share) and a text bar map of the column with the largest gap.

    python cartogram.py <items.json|table.csv> [--opt weight=turnover] [--opt group=sector] [--json]
    python cartogram.py --selftest
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"items", "table"}


def _csv_path(subject) -> bool:
    s = str(subject)
    return isinstance(subject, (str, Path)) and "\n" not in s and len(s) < 400 and s.lower().endswith(".csv") and Path(s).is_file()


def _regions(rows, group):
    txt = [c for c in rows[0] if all(isinstance(r.get(c), str) for r in rows)]
    g = group or next((c for c in txt if len({r[c] for r in rows}) < len(rows)), None)
    if g:
        return g, [str(r[g]) for r in rows]
    key = next((c for c in txt if len({r[c] for r in rows}) == len(rows)), None)
    return None, [str(r[key]) if key else f"#{i}" for i, r in enumerate(rows)]


def apply(subject, kind=None, weight=None, group=None, **opts) -> dict:
    if kind is None and _csv_path(subject):
        kind = "table"   # CSV rows are items; left to the loader, a 2-column name,weight CSV reads as a series (survey 2026-10-24)
    k, rows = load_subject(subject, kind)
    if k not in KINDS or len(rows) < 2:
        raise ValueError(f"cartogram reads 2+ items or table rows, not {k}")
    num = [c for c in rows[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in rows)]
    wcols = [c for c in ([weight] if weight else num) if c in num and min(r[c] for r in rows) >= 0 and sum(r[c] for r in rows) > 0]
    if not wcols:
        raise ValueError("no usable weight column (numeric, no negatives, not all zero)")
    gcol, reg = _regions(rows, group)
    labels = list(dict.fromkeys(reg))
    cnt = {g: reg.count(g) / len(rows) for g in labels}
    findings, best = [], None
    for w in wcols:
        W = sum(r[w] for r in rows)
        area = {g: sum(r[w] for r, x in zip(rows, reg) if x == g) / W for g in labels}
        tv = 0.5 * sum(abs(area[g] - cnt[g]) for g in labels)
        infl = max(labels, key=lambda g: area[g] / cnt[g])
        shr = min(labels, key=lambda g: area[g] / cnt[g])
        f = {"what": f"sized by {w}: map gap {tv:.2f} (total variation); {infl} swells {cnt[infl]:.0%} -> {area[infl]:.0%}, "
                     f"{shr} shrinks {cnt[shr]:.0%} -> {area[shr]:.0%}", "weight": w, "tv": round(tv, 4),
             "inflated": infl, "shrunken": shr, "area": {g: round(a, 4) for g, a in area.items()}}
        findings.append(f)
        best = f if best is None or tv > best["tv"] else best
    findings.sort(key=lambda f: -f["tv"])
    width = max(len(g) for g in labels)
    for g in sorted(labels, key=lambda g: -best["area"][g]):
        findings.append({"what": f"map[{best['weight']}] {g:<{width}} {'#' * max(1, round(best['area'][g] * 40))} "
                                 f"{best['area'][g]:.0%} (count {cnt[g]:.0%})", "region": g})
    return view("cartogram", k, findings, f"{len(labels)} regions{' by ' + gcol if gcol else ''}; most distorting weight "
                f"{best['weight']} (gap {best['tv']:.2f}), {best['inflated']} swells most",
                max_tv=best["tv"], regions=len(labels), group=gcol)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    tu = next(f for f in v["findings"] if f.get("weight") == "turnover")
    ok["probe: turnover gap 0.341 (0.6828/2), reversion swells"] = abs(tu["tv"] - 0.3414) < 1e-3 and tu["inflated"] == "reversion"
    ok["probe: 5 item regions + a 5-line bar map"] = v["stats"]["regions"] == 5 and sum("region" in f for f in v["findings"]) == 5
    rows = [{"sec": "small", "cap": 1}] * 9 + [{"sec": "mega", "cap": 91}]
    g = apply(rows)
    ok["planted: 9 small rows vs 1 mega row, grouped by sector, gap 0.81"] = (
        g["stats"]["group"] == "sec" and abs(g["stats"]["max_tv"] - 0.81) < 1e-9 and g["findings"][0]["inflated"] == "mega")
    same = apply([{"n": "a", "w": 3}, {"n": "b", "w": 3}])
    ok["planted: equal weights draw the count map (gap 0)"] = same["stats"]["max_tv"] == 0.0
    ok["weight= restricts to one column"] = [f["weight"] for f in apply(PROBES["items"], weight="drawdown")["findings"] if "weight" in f] == ["drawdown"]
    with tempfile.TemporaryDirectory() as tmp:
        two, three = Path(tmp) / "two.csv", Path(tmp) / "three.csv"
        two.write_text("name,cap\nAAPL,3000\nMSFT,2800\nXOM,500\n", encoding="utf-8")
        three.write_text("name,sector,cap\nAAPL,tech,3000\nMSFT,tech,2800\nXOM,energy,500\n", encoding="utf-8")
        label = "CLI shape: a CSV FILE of rows is items - 2-column name,cap gives 3 regions, 3-column groups by sector (survey 2026-10-24)"
        try:
            c2, c3 = apply(str(two)), apply(str(three), weight="cap")
            ok[label] = (c2["kind"] == "table" and c2["stats"]["regions"] == 3 and c2["findings"][0]["inflated"] == "AAPL"
                         and c3["stats"]["group"] == "sector" and c3["stats"]["regions"] == 2)
        except ValueError as e:
            ok[f"{label}: {e}"] = False
    try:
        apply([{"n": "a", "w": -1}, {"n": "b", "w": -2}])
        ok["planted bad input (negative weights only) is refused"] = False
    except ValueError:
        ok["planted bad input (negative weights only) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("cartogram", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
