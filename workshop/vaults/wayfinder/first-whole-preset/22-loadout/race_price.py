"""Price the race (22-race.md) from workshop/bench/usage.txt: one line a run, both arms, three weightings.

    python race_price.py [--since N]      rows after line N of usage.txt (the race's own rows)
    python race_price.py --selftest

A run is one question's consecutive rows (phase 1, 2, ...). Units are input-token equivalents at list ratios:
in 1, out 5, cache read R, cache write at its tier. Weightings (the meter is the single point of failure):
  real   1-hour writes 2.0, 5-minute 1.25, read 0.1 (what the rows say was written)
  all5m  every write 1.25, read 0.1
  read05 real tiers, read 0.05
`helpers` = subagents the rows report (their tokens are in the rows: modelUsage holds every model).
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

USAGE = Path(__file__).resolve().parents[5] / "workshop" / "bench" / "usage.txt"
WEIGHTS = {"real": (2.0, 1.25, 0.1), "all5m": (1.25, 1.25, 0.1), "read05": (2.0, 1.25, 0.05)}


def units(row: dict, w: tuple) -> float:
    h1, m5, rd = w
    cw, cw1 = row.get("cache_write", 0) or 0, row.get("cache_write_1h", 0) or 0
    return (row.get("in", 0) or 0) + 5 * (row.get("out", 0) or 0) + rd * (row.get("cache_read", 0) or 0) \
        + h1 * cw1 + m5 * max(cw - cw1, 0)


def runs(rows: list) -> list:
    out = []
    for row in rows:
        if not out or row.get("q") != out[-1][0]["q"] or row.get("phase", 1) <= out[-1][-1].get("phase", 1):
            out.append([])
        out[-1].append(row)
    return out


def table(rows: list) -> list:
    lines, by = [], {}
    for run in runs(rows):
        q = run[0]["q"]
        cost = {k: sum(units(r, w) for r in run) for k, w in WEIGHTS.items()}
        hops = sum(1 for r in run if r.get("fresh_hop"))
        helpers = sum(r.get("subagents", 0) or 0 for r in run)
        usd = sum(r.get("cost_list_usd", 0) or 0 for r in run)
        by.setdefault(q, []).append((cost, run[0]["verdict"], hops, helpers, usd))
        lines.append(f"{q:11} {run[0]['verdict']:5} rows {len(run)} hops {hops} helpers {helpers} "
                     + " ".join(f"{k} {v:,.0f}" for k, v in cost.items()) + f" cli ${usd:.2f}")
    for q, got in by.items():
        lines.append(f"MEDIAN {q:11} n {len(got)} right {sum(v == 'RIGHT' for _, v, *_ in got)} hops "
                     f"{sum(h for *_, h, _, _ in got)} helpers {sum(x for *_, x, _ in got)} "
                     + " ".join(f"{k} {statistics.median(c[k] for c, *_ in got):,.0f}" for k in WEIGHTS)
                     + f" cli ${statistics.median(u for *_, u in got):.2f}")
    for long in [q for q in by if q.endswith("-long") and q[:-5] + "-fresh" in by]:
        for k in WEIGHTS:
            a = statistics.median(c[k] for c, *_ in by[long])
            b = statistics.median(c[k] for c, *_ in by[long[:-5] + "-fresh"])
            lines.append(f"{long[:-5]}: fresh vs long, {k}: {100 * (b - a) / a:+.1f}%")
    return lines


def selftest() -> int:
    """A known answer: two runs of one arm, the second dearer; a write at 1h costs 2x its tokens."""
    rows = [{"q": "race-long", "verdict": "RIGHT", "phase": 1, "in": 0, "out": 0, "cache_read": 1000, "cache_write": 100,
             "cache_write_1h": 100},
            {"q": "race-long", "verdict": "RIGHT", "phase": 2, "in": 10, "out": 2, "cache_read": 0, "cache_write": 0},
            {"q": "race-fresh", "verdict": "RIGHT", "phase": 1, "in": 0, "out": 0, "cache_read": 0, "cache_write": 100,
             "cache_write_1h": 0, "fresh_hop": True}]
    got = runs(rows)
    ok = (len(got) == 2 and units(rows[0], WEIGHTS["real"]) == 300 and units(rows[0], WEIGHTS["all5m"]) == 225
          and units(rows[1], WEIGHTS["real"]) == 20 and units(rows[2], WEIGHTS["real"]) == 125
          and table(rows)[-3] == "race: fresh vs long, real: -60.9%")
    print("RACE PRICE OK" if ok else "RACE PRICE FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    since = int(sys.argv[sys.argv.index("--since") + 1]) if "--since" in sys.argv else 0
    rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines()[since:] if line.strip()]
    print("\n".join(table([r for r in rows if str(r.get("q", "")).startswith("race-")])))
