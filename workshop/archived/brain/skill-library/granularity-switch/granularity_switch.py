"""granularity_switch - regroup items coarser and finer and test conclusion stability
(backs the granularity-switch skill).

The series' step changes are summed into non-overlapping blocks of b = 1, 2, 3, 4, 6, 8 steps, keeping each grain
with 4+ blocks. These are the bar sizes. At each grain the lens records three conclusions: the drift sign (mean
block change), whether most blocks are up, and the lag-1 autocorrelation sign (trend or reversion). It also gives the
variance ratio var(block) / (b * var(step)), where above 1 means trending and below 1 means mean-reverting. A
conclusion that is not the same at every grain depends on the bar size. Prices are turned into steps; pass
`--opt mode=increments` for P&L or returns.

    python granularity_switch.py <series> [--opt mode=auto] [--json]
    python granularity_switch.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, mean, report, run_cli, sd, view  # noqa: E402

KINDS = {"series"}
GRAINS = (1, 2, 3, 4, 6, 8)


def sign(v, eps=1e-12):
    return "+" if v > eps else "-" if v < -eps else "0"


def apply(subject, kind=None, mode="auto", **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 9:
        raise ValueError(f"granularity-switch needs a series of 9+ points, got {k}")
    levels = mode == "levels" or (mode == "auto" and min(x) > 0 and mean(abs(v) for v in diff(x)) < 0.05 * mean(x))
    inc = diff(x) if levels else list(x)
    v1 = sd(inc) ** 2
    rows = []
    for b in GRAINS:
        blocks = [sum(inc[i:i + b]) for i in range(0, len(inc) - b + 1, b)]
        if len(blocks) < 4:
            continue
        ac = corr(blocks[:-1], blocks[1:])
        up = sum(v > 0 for v in blocks) / len(blocks)
        vr = (sd(blocks) ** 2) / (b * v1) if v1 else 1.0
        rows.append({"grain": b, "blocks": len(blocks), "drift": sign(mean(blocks)), "majority_up": up > 0.5,
                     "autocorr": sign(ac, 0.05), "vr": round(vr, 3), "up_share": round(up, 3), "ac": round(ac, 3)})
    if len(rows) < 2:
        raise ValueError("series too short for two grains")
    findings = [{"what": f"grain {r['grain']} ({r['blocks']} blocks): drift {r['drift']}, {100 * r['up_share']:.0f}% up, "
                         f"autocorr {r['ac']:+.2f}, variance ratio {r['vr']:.2f}", **r} for r in rows]
    unstable = []
    for c, name in (("drift", "drift sign"), ("majority_up", "most bars up"), ("autocorr", "autocorrelation sign")):
        seen = {str(r[c]) for r in rows}
        if len(seen) > 1:
            unstable.append(name)
            flips = [r["grain"] for a, r in zip(rows, rows[1:]) if a[c] != r[c]]
            findings.insert(0, {"what": f"UNSTABLE: '{name}' changes with bar size (first change at grain {flips[0]}): "
                                        + ", ".join(f"b{r['grain']}={r[c]}" for r in rows), "unstable": name})
    return view("granularity-switch", k, findings,
                f"{len(rows)} grains (1-{rows[-1]['grain']} steps); unstable conclusions: {', '.join(unstable) or 'none'}",
                unstable=unstable, grains=[r["grain"] for r in rows])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: read as prices, grains 1-4 kept (6 and 8 give under 4 blocks)"] = v["stats"]["grains"] == [1, 2, 3, 4]
    ok["probe: drift sign is + at every grain (net +9.8)"] = all(f.get("drift") == "+" for f in v["findings"] if "grain" in f)
    p = apply([2.0, -1.0] * 12, mode="increments")
    ok["planted [2,-1] zigzag: 'most bars up' flips between grain 1 and 2"] = "most bars up" in p["stats"]["unstable"]
    ok["planted zigzag: grain 1 autocorr negative (reversion)"] = next(f for f in p["findings"] if f.get("grain") == 1)["autocorr"] == "-"
    q = apply([1.0, 1.1, 0.9, 1.0, 1.05, 0.95, 1.0, 1.1, 0.9, 1.0, 1.05, 0.95, 1.0, 1.1, 0.9, 1.0], mode="increments")
    ok["planted steady positive steps: drift stable"] = "drift sign" not in q["stats"]["unstable"]
    ok["variance ratio near 1 at grain 1 by construction"] = all(abs(f["vr"] - 1) < 1e-9 for f in q["findings"] if f.get("grain") == 1)
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (3 points) is refused"] = False
    except ValueError:
        ok["planted bad input (3 points) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("granularity-switch", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
