"""anamorphosis - reweight the average of a set of items and see how the picture bends (backs the anamorphosis skill).

An equal-weight average treats every item as one vote. For each metric column M and each weight column W
(numeric, no negatives, not all zero), the lens computes the W-weighted mean of M, its shift from the equal-weight
mean in standard deviations of M, and the DRIVER: the item whose excess weight (w_i/sum(w) - 1/n) times its
deviation (m_i - mean) contributes most to the shift. `weight=` and `metric=` restrict the sweep.

    python anamorphosis.py <items.json|table.csv> [--opt weight=turnover] [--opt metric=sharpe] [--json]
    python anamorphosis.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, report, run_cli, sd, view  # noqa: E402

KINDS = {"items", "table"}


def _num(rows):
    return [c for c in rows[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in rows)]


def _names(rows):
    key = next((k for k in rows[0] if isinstance(rows[0][k], str) and len({str(r[k]) for r in rows}) == len(rows)), None)
    return [str(r[key]) if key else f"#{i}" for i, r in enumerate(rows)]


def apply(subject, kind=None, weight=None, metric=None, **opts) -> dict:
    k, rows = load_subject(subject, kind)
    if k not in KINDS or len(rows) < 2:
        raise ValueError(f"anamorphosis reads 2+ items or table rows, not {k}")
    num, names, n = _num(rows), _names(rows), len(rows)
    wcols = [c for c in ([weight] if weight else num) if c in num and min(r[c] for r in rows) >= 0 and sum(r[c] for r in rows) > 0]
    if not wcols:
        raise ValueError("no usable weight column (numeric, no negatives, not all zero)")
    findings = []
    for w in wcols:
        ws = [r[w] for r in rows]
        W = sum(ws)
        for m in ([metric] if metric else num):
            if m == w:
                continue
            ms = [r[m] for r in rows]
            eq, wm, s = mean(ms), sum(a * b for a, b in zip(ws, ms)) / W, sd(ms)
            contrib = [(ws[i] / W - 1 / n) * (ms[i] - eq) for i in range(n)]
            d = max(range(n), key=lambda i: abs(contrib[i]))
            shift = 0.0 if s == 0 else (wm - eq) / s
            findings.append({"what": f"{m} weighted by {w}: {eq:.4g} equal -> {wm:.4g} weighted ({shift:+.2f} sd); "
                                     f"driver {names[d]} holds {ws[d] / W:.0%} of the {w} weight vs {1 / n:.0%} equal",
                             "metric": m, "weight": w, "equal": round(eq, 6), "weighted": round(wm, 6),
                             "shift_sd": round(shift, 3), "driver": names[d]})
    if not findings:
        raise ValueError("need a metric column besides the weight column")
    findings.sort(key=lambda f: -abs(f["shift_sd"]))
    top = findings[0]
    return view("anamorphosis", k, findings, f"{len(findings)} reweightings; biggest bend {top['metric']} by "
                f"{top['weight']} {top['shift_sd']:+.2f} sd, driven by {top['driver']}",
                max_shift_sd=top["shift_sd"], weights=wcols)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe: 3 weight columns x 2 metrics = 6 reweightings"] = len(v["findings"]) == 6
    st = next(f for f in v["findings"] if f["metric"] == "sharpe" and f["weight"] == "turnover")
    ok["probe: sharpe by turnover 0.66 -> 0.5207 (3.02/5.8), driven by reversion"] = (
        st["equal"] == 0.66 and abs(st["weighted"] - 3.02 / 5.8) < 1e-6 and st["driver"] == "reversion")
    flat = [{"n": "a", "x": 1, "w": 2}, {"n": "b", "x": 5, "w": 2}, {"n": "c", "x": 9, "w": 2}]
    ok["planted: equal weights bend nothing (0 sd)"] = apply(flat, weight="w")["findings"][0]["shift_sd"] == 0.0
    whale = [{"n": "minnow", "ret": 0.10, "cap": 1}, {"n": "carp", "ret": 0.12, "cap": 1}, {"n": "whale", "ret": -0.30, "cap": 98}]
    wv = apply(whale, weight="cap")["findings"][0]
    ok["planted: a 98% whale drags the mean from -0.027 to -0.2918"] = (
        abs(wv["weighted"] + 0.2918) < 1e-9 and wv["driver"] == "whale")
    ok["negative weight column is skipped"] = apply([{"n": "a", "x": 1, "g": -1, "w": 1}, {"n": "b", "x": 2, "g": 3, "w": 1}])["stats"]["weights"] == ["x", "w"]
    try:
        apply([{"n": "a", "x": 1, "w": -1}, {"n": "b", "x": 2, "w": -3}], weight="w")
        ok["planted bad input (only a negative weight) is refused"] = False
    except ValueError:
        ok["planted bad input (only a negative weight) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("anamorphosis", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
