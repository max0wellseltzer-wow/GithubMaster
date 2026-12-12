"""veil-of-ignorance - choose an option before you know which position you will hold (backs veil-of-ignorance).

    python veil_of_ignorance.py --selftest
    python veil_of_ignorance.py <file.json|csv> [--json] [--opt costs=drawdown,turnover] [--opt raw=1]
Rows are options; each numeric column is a position you might land in (a party, a lane, a metric). Columns are
min-max scaled to 0..1 (unless raw=1) and cost-like columns (cost, drawdown, turnover, loss, risk, fee, vol, or
those named in costs=) are flipped so higher is always better. Behind the veil each option is scored by its WORST
position (maximin, Rawls) and its MEAN position (equal odds, Harsanyi); the lens reports both winners, whether they
disagree, and for each option the position that would hurt you most.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, mean, numeric_columns, report, run_cli, view  # noqa: E402

NAME = "veil-of-ignorance"
COSTLIKE = re.compile(r"cost|drawdown|\bdd\b|turnover|loss|risk|fee|vol|slippage|latency|error|debt|pain", re.I)


def apply(subject, kind=None, **opts) -> dict:
    k, rows = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "items"))
    if k not in ("items", "table"):
        raise ValueError(f"{NAME} reads items or a table of options, not {k}")
    cols = numeric_columns(rows)
    if len(rows) < 2 or len(cols) < 2:
        raise ValueError(f"{NAME} needs >= 2 options and >= 2 numeric positions (have {len(rows)} x {cols})")
    named = {c.strip() for c in str(opts.get("costs", "")).split(",") if c.strip()}
    costs = [c for c in cols if c in named or (not named and COSTLIKE.search(c))]
    raw = bool(opts.get("raw"))
    scaled = {}
    for c in cols:
        v = [float(r[c]) for r in rows]
        lo, hi = min(v), max(v)
        s = v if raw else [0.5 if hi == lo else (x - lo) / (hi - lo) for x in v]
        scaled[c] = [(-x if raw else 1 - x) if c in costs else x for x in s]
    f, table = [], []
    for i, r in enumerate(rows):
        pos = {c: scaled[c][i] for c in cols}
        worst = min(pos, key=pos.get)
        table.append((label_of(r, i), min(pos.values()), mean(pos.values()), worst))
    by_min = max(table, key=lambda t: (t[1], t[2]))
    by_mean = max(table, key=lambda t: (t[2], t[1]))
    for lab, mn, me, worst in sorted(table, key=lambda t: -t[1]):
        tag = (" <- maximin" if lab == by_min[0] else "") + (" <- mean" if lab == by_mean[0] else "")
        f.append({"what": f"{lab}: worst position {worst} = {mn:.2f}, mean {me:.2f}{tag}", "option": lab,
                  "min": round(mn, 4), "mean": round(me, 4), "worst_position": worst})
    agree = by_min[0] == by_mean[0]
    if not agree:
        f.append({"what": f"the veil splits: equal odds pick {by_mean[0]} but the worst-off position prefers {by_min[0]} "
                          f"(mean gives up {by_mean[2] - by_min[2]:.2f}, floor rises {by_min[1] - by_mean[1]:.2f})"})
    return view(NAME, k, f, f"{len(rows)} options x {len(cols)} positions (costs flipped: {costs}); maximin {by_min[0]}, "
                f"mean {by_mean[0]} - {'agree' if agree else 'DISAGREE'}", maximin=by_min[0], mean_choice=by_mean[0],
                agree=agree, costs=costs)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"])
    ok["probe: drawdown and turnover are flipped as costs, sharpe is not"] = set(p["stats"]["costs"]) == {"turnover", "drawdown"}
    ok["probe: trend is the mean choice (best sharpe, low turnover, low drawdown)"] = p["stats"]["mean_choice"] == "trend"
    ok["probe: every option names its worst position"] = all(d.get("worst_position") for d in p["findings"] if "option" in d)
    plant = [{"name": "boom", "a": 10, "b": 10, "c": 0}, {"name": "even", "a": 6, "b": 6, "c": 6}]
    q = apply(plant, raw=1)
    ok["planted: raw payoffs - mean picks boom (6.67), maximin picks even (6), they disagree"] = (
        q["stats"]["mean_choice"] == "boom" and q["stats"]["maximin"] == "even" and q["stats"]["agree"] is False)
    r = apply([{"name": "x", "gain": 1, "pain": 5}, {"name": "y", "gain": 2, "pain": 1}], costs="pain")
    ok["costs= override flips the named column: y dominates"] = r["stats"]["maximin"] == "y" and r["stats"]["costs"] == ["pain"]
    ok["constant column scales to 0.5, no division by zero"] = apply(
        [{"name": "u", "a": 1, "b": 3}, {"name": "v", "a": 1, "b": 4}])["stats"]["maximin"] == "v"
    try:
        apply(PROBES["text"], kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
