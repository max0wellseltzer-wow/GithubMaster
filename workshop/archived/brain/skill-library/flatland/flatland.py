"""flatland - aggregate a table over one dimension and report patterns that appear or vanish (backs the flatland skill).

Pick a dimension to collapse: a text column (its groups), or a numeric column cut into `bins` quantile groups (default
3). Rows are averaged within each group, which flattens that dimension away. For every other pair of numeric columns
the lens compares the row-level correlation with the group-level one. It flags patterns that VANISH (strong by rows,
weak or flipped by groups), APPEAR (weak by rows, strong by groups) or FLIP sign. This is the ecological fallacy
seen from flatland. With few groups the group-level r is noisy, which is the warning itself.

    python flatland.py <items.json|table.csv> [--opt by=column] [--opt bins=3] [--json]
    python flatland.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, load_subject, mean, report, run_cli, view  # noqa: E402

KINDS = {"items", "table"}


def columns(rows):
    keys = [k for k in rows[0]]
    num = [k for k in keys if all(isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) for r in rows)]
    cat = [k for k in keys if k not in num and 1 < len({str(r.get(k)) for r in rows}) < len(rows)]
    return num, cat


def groups_for(rows, by, num, bins):
    if by in num:
        order = sorted(range(len(rows)), key=lambda i: rows[i][by])
        size = len(rows) / bins
        return {f"{by} bin {int(pos // size) + 1}": None for pos in range(len(rows))}, \
            {i: f"{by} bin {int(pos // size) + 1}" for pos, i in enumerate(order)}
    labels = {i: str(r[by]) for i, r in enumerate(rows)}
    return dict.fromkeys(labels.values()), labels


def apply(subject, kind=None, by=None, bins=3, **opts) -> dict:
    k, rows = load_subject(subject, kind)
    if k not in KINDS or not rows:
        raise ValueError(f"flatland reads items or a table, not {k}")
    num, cat = columns(rows)
    dims = [by] if by else (cat or num)
    findings, checked = [], 0
    for d in dims:
        if d not in num and d not in cat:
            raise ValueError(f"no column {d!r} to collapse")
        names, label = groups_for(rows, d, num, int(bins))
        if len(names) < 3:
            continue
        others = [c for c in num if c != d]
        for i, x in enumerate(others):
            for y in others[i + 1:]:
                gx = [mean(rows[j][x] for j in label if label[j] == g) for g in names]
                gy = [mean(rows[j][y] for j in label if label[j] == g) for g in names]
                r_row, r_grp = corr([r[x] for r in rows], [r[y] for r in rows]), corr(gx, gy)
                checked += 1
                if abs(r_row) >= 0.3 and r_row * r_grp < 0 and abs(r_grp) >= 0.3:
                    tag = "FLIPS"
                elif abs(r_row) >= 0.3 and abs(r_grp) < 0.3:
                    tag = "VANISHES"
                elif abs(r_row) < 0.3 and abs(r_grp) >= 0.7:
                    tag = "APPEARS"
                elif abs(r_grp) - abs(r_row) >= 0.4:
                    tag = "AMPLIFIES"
                else:
                    tag = "holds"
                findings.append({"what": f"{x} vs {y} collapsing {d} into {len(names)} groups: rows r={r_row:+.2f}, "
                                         f"groups r={r_grp:+.2f} -> {tag}", "x": x, "y": y, "collapsed": d,
                                 "r_rows": round(r_row, 3), "r_groups": round(r_grp, 3), "tag": tag})
    if not checked:
        raise ValueError("need 3+ numeric columns or a grouping column with 3+ groups")
    findings.sort(key=lambda f: (f["tag"] == "holds", -abs(f["r_rows"] - f["r_groups"])))
    changed = sum(1 for f in findings if f["tag"] != "holds")
    return view("flatland", k, findings, f"{checked} pair-collapses; {changed} pattern(s) appear, vanish or flip "
                                         f"when a dimension is flattened", checked=checked, changed=changed)


def _selftest() -> bool:
    import random
    ok = {}
    v = apply(PROBES["items"])
    ok["probe: every numeric pair checked under each collapse"] = v["stats"]["checked"] == 3
    ok["probe: row r matches pov_core corr"] = any(
        abs(f["r_rows"] - corr([r["sharpe"] for r in PROBES["items"]], [r["drawdown"] for r in PROBES["items"]])) < 1e-3
        for f in v["findings"] if {f["x"], f["y"]} == {"sharpe", "drawdown"})
    rng = random.Random("flatland/selftest")
    rows = []
    for g, base in (("a", 0), ("b", 2), ("c", 4)):          # within groups y falls with x; group means rise together
        for i in range(8):
            x = base + i + rng.random() * 0.1
            rows.append({"grp": g, "x": x, "y": base - 3 * i + rng.random() * 0.1})
    p = apply(rows, by="grp")
    f = p["findings"][0]
    ok["planted ecological flip found (rows negative, groups positive)"] = (
        f["tag"] == "FLIPS" and f["r_rows"] < 0 < f["r_groups"])
    ok["text grouping column detected automatically"] = apply(rows)["findings"][0]["collapsed"] == "grp"
    ok["probe has no text groups, so each numeric column is collapsed into 3 bins"] = (
        {f["collapsed"] for f in v["findings"]} == {"sharpe", "turnover", "drawdown"}
        and all("3 groups" in f["what"] for f in v["findings"]))
    try:
        apply([{"a": 1, "b": 2}, {"a": 2, "b": 3}])
        ok["planted bad input (2 columns, nothing to collapse) is refused"] = False
    except ValueError:
        ok["planted bad input (2 columns, nothing to collapse) is refused"] = True
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("flatland", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
