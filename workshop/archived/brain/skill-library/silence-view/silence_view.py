"""silence_view - find actors whose activity counts dropped to zero (backs the silence-view skill).

Input: items or a table, one row per actor (feed, poster, trader, venue), with a name column and one numeric count
column per period in time order; or a single series of counts (one actor). For every actor that was active and then
ends in a run of >= `min_run` zero periods (default 2), the lens reports when it went silent and the Poisson chance
of that many zero periods at its own earlier rate: exp(-rate x run). A small chance means a real stop, not a lull.

    python silence_view.py <counts.csv|items.json|series> [--opt min_run=2] [--json]
    python silence_view.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"items", "table", "series"}


def _actors(k, data):
    if k == "series":
        return ["series"], [list(range(len(data)))], [data]
    cols = [c for c in data[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in data)]
    key = next((c for c in data[0] if c not in cols and len({str(r[c]) for r in data}) == len(data)), None)
    names = [str(r[key]) if key else f"#{i}" for i, r in enumerate(data)]
    return names, [cols] * len(data), [[float(r[c]) for c in cols] for r in data]


def apply(subject, kind=None, min_run=2, **opts) -> dict:
    k, data = load_subject(subject, kind)
    if k not in KINDS or not data:
        raise ValueError(f"silence-view reads count rows or a count series, not {k}")
    names, periods, counts = _actors(k, data)
    if not counts[0] or len(counts[0]) < 3:
        raise ValueError("need 3+ periods of counts")
    if any(c < 0 for row in counts for c in row):
        raise ValueError("counts cannot be negative")
    findings, never = [], []
    for name, per, c in zip(names, periods, counts):
        last = max((i for i, v in enumerate(c) if v > 0), default=-1)
        if last < 0:
            never.append(name)
            continue
        run = len(c) - 1 - last
        if run < int(min_run):
            continue
        rate = sum(c[:last + 1]) / (last + 1)
        p = math.exp(-rate * run)
        findings.append({"what": f"{name} went silent after period {per[last]} (rate {rate:.3g}/period), "
                                 f"{run} zero periods since; chance by luck {p:.2g}"
                                 + (" - a real stop" if p < 0.05 else " - plausibly a lull"),
                         "actor": name, "last_active": per[last], "run": run, "rate": round(rate, 4), "p_luck": p})
    findings.sort(key=lambda f: f["p_luck"])
    real = sum(f["p_luck"] < 0.05 for f in findings)
    return view("silence-view", k, findings, f"{len(findings)} of {len(names)} actors went silent ({real} beyond "
                f"luck at p<0.05); {len(never)} never active", silent=len(findings), real_stops=real, never=never)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe: strategy items have no trailing silence"] = v["stats"]["silent"] == 0
    rows = [{"feed": "halts", "w1": 9, "w2": 11, "w3": 10, "w4": 0, "w5": 0, "w6": 0},
            {"feed": "fx", "w1": 1, "w2": 0, "w3": 1, "w4": 0, "w5": 1, "w6": 1},
            {"feed": "rare", "w1": 0, "w2": 1, "w3": 0, "w4": 0, "w5": 0, "w6": 0},
            {"feed": "dead", "w1": 0, "w2": 0, "w3": 0, "w4": 0, "w5": 0, "w6": 0}]
    s = apply(rows)
    by = {f["actor"]: f for f in s["findings"]}
    ok["planted: halts (rate 10) silent since w3, a real stop (p ~ e^-30)"] = (
        by["halts"]["last_active"] == "w3" and by["halts"]["p_luck"] < 1e-10)
    ok["planted: rare (rate 0.5, 4 zeros) is plausibly a lull (p = e^-2)"] = abs(by["rare"]["p_luck"] - math.exp(-2)) < 1e-12
    ok["planted: fx still active and dead never active"] = "fx" not in by and s["stats"]["never"] == ["dead"]
    ok["series of counts: one actor, silent 3 periods"] = apply([4.0, 5.0, 3.0, 0.0, 0.0, 0.0])["findings"][0]["run"] == 3
    try:
        apply([{"n": "a", "p1": 1, "p2": -2, "p3": 0}, {"n": "b", "p1": 1, "p2": 2, "p3": 0}])
        ok["planted bad input (negative count) is refused"] = False
    except ValueError:
        ok["planted bad input (negative count) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("silence-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
