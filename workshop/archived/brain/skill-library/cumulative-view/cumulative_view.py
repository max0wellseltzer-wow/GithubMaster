"""cumulative_view - switch to cumulative sums and find where most of the total accumulates
(backs the cumulative-view skill).

Input is a series of increments: P&L per trade, returns, counts. If it looks like levels (all positive, with lag-1
autocorrelation above 0.9 or a mean step under 5% of the mean level) the steps are used instead, or force it with `--opt mode=levels|increments`. The lens
runs the running total and reports four things. The SHORTEST contiguous window that holds `share` (default 80%) of
the net total. The point where half the total was reached. The peak of the running total and the amount given back
after it. The longest flat stretch, where the running total moved less than 5% of its range.

    python cumulative_view.py <series> [--opt share=0.8] [--opt mode=auto] [--json]
    python cumulative_view.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, mean, report, run_cli, view  # noqa: E402

KINDS = {"series"}


def shortest_window(inc, target):
    """Shortest [i, j) whose sum reaches target (same sign); O(n^2) on prefix sums, fine to a few thousand points."""
    pre = [0.0]
    for v in inc:
        pre.append(pre[-1] + v)
    best = None
    for i in range(len(inc)):
        for j in range(i + 1, len(inc) + 1):
            if best and j - i >= best[1] - best[0]:
                break
            s = pre[j] - pre[i]
            if (target > 0 and s >= target) or (target < 0 and s <= target):
                best = (i, j)
                break
    return best


def apply(subject, kind=None, share=0.8, mode="auto", **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 3:
        raise ValueError(f"cumulative-view needs a series of 3+ values, got {k}")
    levels = mode == "levels" or (mode == "auto" and min(x) > 0 and (
        corr(x[:-1], x[1:]) > 0.9 or mean(abs(v) for v in diff(x)) < 0.05 * mean(x)))
    inc = diff(x) if levels else list(x)
    cum, run = [], 0.0
    for v in inc:
        run += v
        cum.append(run)
    total = cum[-1]
    f = [{"what": f"read as {'levels -> steps' if levels else 'increments'}; net total {total:+.4g} over {len(inc)} steps",
          "total": round(total, 6)}]
    stats = {"total": round(total, 6), "levels": levels}
    if total:
        w = shortest_window(inc, float(share) * total)
        if w:
            f.append({"what": f"{100 * float(share):.0f}% of the net total came in steps {w[0] + 1}-{w[1]} "
                              f"({w[1] - w[0]} of {len(inc)} steps = {100 * (w[1] - w[0]) / len(inc):.0f}% of the time)",
                      "window": [w[0] + 1, w[1]]})
            stats["window_frac"] = round((w[1] - w[0]) / len(inc), 3)
        half = next(i for i, c in enumerate(cum) if (c >= total / 2 if total > 0 else c <= total / 2))
        f.append({"what": f"half the total was reached by step {half + 1} of {len(inc)}", "half_at": half + 1})
        stats["half_at"] = half + 1
    pk = max(range(len(cum)), key=lambda i: cum[i] if total >= 0 else -cum[i])
    give = cum[pk] - total
    f.append({"what": f"running total peaked at {cum[pk]:+.4g} (step {pk + 1}); {abs(give):.4g} given back since",
              "peak_at": pk + 1, "giveback": round(abs(give), 6)})
    stats.update(peak_at=pk + 1, giveback=round(abs(give), 6))
    rng = (max(cum) - min(cum)) or 1.0
    best, i = (0, 0), 0
    for j in range(len(cum)):
        while max(cum[i:j + 1]) - min(cum[i:j + 1]) > 0.05 * rng:
            i += 1
        if j - i > best[1] - best[0]:
            best = (i, j)
    if best[1] > best[0]:
        f.append({"what": f"longest flat stretch: steps {best[0] + 1}-{best[1] + 1} ({best[1] - best[0] + 1} steps) "
                          f"added under 5% of the range", "flat": [best[0] + 1, best[1] + 1]})
    return view("cumulative-view", k, f, f"net {total:+.4g}; {100 * float(share):.0f}% of it arrived in "
                                        f"{100 * stats.get('window_frac', 1):.0f}% of the steps; giveback from peak "
                                        f"{abs(give):.4g}", **stats)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: read as levels, net total 9.8"] = v["stats"]["levels"] and abs(v["stats"]["total"] - 9.8) < 1e-9
    ok["probe: half the total reached somewhere inside the series"] = 1 <= v["stats"]["half_at"] <= 23
    p = apply([0, 0, 0, 10, 0, 0, 0, 0], mode="increments")
    ok["planted: a single burst holds 80% in one step (step 4)"] = p["findings"][1]["window"] == [4, 4]
    q = apply([5, 5, -6], mode="increments")
    ok["planted giveback: peak 10 then 6 given back"] = q["stats"]["peak_at"] == 2 and abs(q["stats"]["giveback"] - 6) < 1e-9
    ok["shortest_window helper on a hand case"] = shortest_window([1, -5, 3, 3, -1], 6) == (2, 4)
    r = apply([1, 1, 0, 0, 0, 0, 0, 1], mode="increments")
    ok["planted flat stretch found (steps 3-7)"] = any(f.get("flat") == [2, 7] or f.get("flat") == [3, 7] for f in r["findings"])
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("cumulative-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
