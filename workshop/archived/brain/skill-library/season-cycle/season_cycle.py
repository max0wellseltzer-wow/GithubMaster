"""season_cycle - label each bar of a series as growth, peak, decline or trough and report the current phase, phase
durations, per-phase mean move and completed cycles (backs the season-cycle skill). TIME lens.

Turning points come from a zigzag on a short moving average: a reversal counts once the smoothed series moves more
than --opt pct (default max(1%, 3 x median absolute bar change)) from the last extreme. Bars within --opt band (1) of a
peak or trough take that label; bars between trough and peak are growth, between peak and trough decline. The last
leg is unconfirmed. Paper-only for trading series.

    python season_cycle.py --selftest
    python season_cycle.py <series.csv|numbers> [--opt w=3 --opt pct=0.02] [--json]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, median, moving_average, report, run_cli, view  # noqa: E402

NAME = "season-cycle"
KINDS = {"series"}
PHASES = ("growth", "peak", "decline", "trough")


def zigzag(x: list, pct: float) -> list:
    """[(index, 'peak'|'trough')] of confirmed turning points."""
    pts, hi, lo, hi_i, lo_i, trend = [], x[0], x[0], 0, 0, 0
    for i, v in enumerate(x):
        if v > hi:
            hi, hi_i = v, i
        if v < lo:
            lo, lo_i = v, i
        if trend >= 0 and hi and (hi - v) / abs(hi) > pct:
            if trend == 1 or (hi - x[0]) / abs(x[0]) > pct:      # the first leg counts only if it really rose
                pts.append((hi_i, "peak"))
            trend, lo, lo_i = -1, v, i
        elif trend <= 0 and lo and (v - lo) / abs(lo) > pct:
            if trend == -1 or (x[0] - lo) / abs(x[0]) > pct:
                pts.append((lo_i, "trough"))
            trend, hi, hi_i = 1, v, i
    return pts


def apply(subject, kind=None, w=3, pct=None, band=1, **opts) -> dict:
    kd, x = load_subject(subject, kind)
    if kd != "series":
        raise ValueError(f"season-cycle reads a series, not {kd}")
    if len(x) < 8 or any(v == 0 for v in x):
        raise ValueError("season-cycle needs at least 8 non-zero values")
    sm = moving_average(x, int(w))
    moves = [abs(b / a - 1) for a, b in zip(x, x[1:])]
    pct = float(pct) if pct else max(0.01, 3 * median(moves))
    turns = zigzag(sm, pct)
    lab = [None] * len(x)
    for (i, t), nxt in zip(turns, turns[1:] + [(len(x), None)]):
        for j in range(i, nxt[0]):
            lab[j] = "decline" if t == "peak" else "growth"
    first = turns[0] if turns else None
    for j in range(first[0] if first else len(x)):
        lab[j] = ("growth" if first[1] == "peak" else "decline") if first else ("growth" if sm[-1] >= sm[0] else "decline")
    for i, t in turns:
        for j in range(max(0, i - int(band)), min(len(x), i + int(band) + 1)):
            lab[j] = t
    runs, start = [], 0
    for j in range(1, len(x) + 1):
        if j == len(x) or lab[j] != lab[start]:
            runs.append((lab[start], start, j - 1))
            start = j
    ret = {p: [math.log(x[j + 1] / x[j]) for j in range(len(x) - 1) if lab[j + 1] == p and x[j] > 0 < x[j + 1]] for p in PHASES}
    troughs = [i for i, t in turns if t == "trough"]
    cycles = max(0, len(troughs) - 1)
    f = [{"what": f"{p} bars {a}-{b} ({b - a + 1} bars)", "phase": p} for p, a, b in runs]
    for p in PHASES:
        if ret[p]:
            f.append({"what": f"{p}: {sum(1 for v in lab if v == p)} bars, mean log move {mean(ret[p]) * 100:+.2f}% per bar"})
    now = lab[-1]
    return view(NAME, kd, f, f"now in {now} (bar {len(x) - 1}, {runs[-1][2] - runs[-1][1] + 1} bars in, unconfirmed); "
                f"{len(turns)} turning points, {cycles} full cycles at {pct:.1%} reversal", phase=now, labels=lab,
                turns=turns, cycles=cycles, pct=round(pct, 5))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: the 105 -> 97.5 drop gives a peak at bar 7 and a trough at bar 10"] = (
        p["stats"]["turns"] == [(7, "peak"), (10, "trough")] and p["stats"]["labels"][8] != "growth")
    ok["probe series: ends in growth or peak (new highs at the end)"] = p["stats"]["phase"] in ("growth", "peak")
    sine = [100 + 10 * math.sin(2 * math.pi * i / 20) for i in range(60)]
    s = apply(sine, w=1, pct=0.05)
    ok["planted sine (period 20): 3 peaks, 3 troughs, 2 full cycles"] = (
        [t for _, t in s["stats"]["turns"]].count("peak") == 3 and s["stats"]["cycles"] == 2)
    ok["planted sine: peaks land near bars 5, 25, 45"] = [i for i, t in s["stats"]["turns"] if t == "peak"] == [5, 25, 45]
    up = [100 * 1.01 ** i for i in range(30)]
    ok["planted steady rise: all growth, no turning point"] = set(apply(up)["stats"]["labels"]) == {"growth"}
    ok["zigzag on a V finds one trough"] = zigzag([10, 8, 6, 4, 6, 8, 10], 0.1) == [(3, "trough")]
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (3-bar series) is refused"] = False
    except ValueError:
        ok["planted bad input (3-bar series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
