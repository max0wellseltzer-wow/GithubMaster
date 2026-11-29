"""aperture-sweep - sweep a window size over a series and report where a statistic's conclusion flips (backs aperture-sweep).

    python aperture_sweep.py --selftest
    python aperture_sweep.py <file|series> [--opt stat=momentum|trend|autocorr] [--json]
momentum: sign of the trailing w-bar move at the last bar.  trend: is the last price above its w-bar mean.
autocorr: sign of the lag-1 autocorrelation of steps over the last w steps (trend-like vs reverting).
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, mean, report, run_cli, view  # noqa: E402

NAME = "aperture-sweep"


def stat_at(x: list, w: int, stat: str):
    if stat == "momentum":
        v = x[-1] - x[-1 - w]
        return v, "up" if v > 0 else "down" if v < 0 else "flat"
    if stat == "trend":
        v = x[-1] - mean(x[-w:])
        return v, "above mean" if v > 0 else "below mean" if v < 0 else "at mean"
    d = diff(x)[-w:]
    v = corr(d[:-1], d[1:])
    return v, "trending" if v > 0 else "reverting" if v < 0 else "none"


def apply(subject, kind=None, stat="momentum", **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"aperture-sweep reads a series, not {k}")
    if stat not in ("momentum", "trend", "autocorr"):
        raise ValueError(f"unknown stat {stat!r}")
    lo = 4 if stat == "autocorr" else 2 if stat == "trend" else 1
    hi = len(x) - 1
    if hi - lo < 2:
        raise ValueError("aperture-sweep needs a longer series")
    sweep = [(w, *stat_at(x, w, stat)) for w in range(lo, hi + 1)]
    f, flips, runs = [], [], []
    start = sweep[0]
    for prev, cur in zip(sweep, sweep[1:]):
        if cur[2] != prev[2]:
            flips.append(cur[0])
            runs.append((start[0], prev[0], prev[2]))
            start = cur
    runs.append((start[0], sweep[-1][0], sweep[-1][2]))
    for a, b, lab in runs:
        f.append({"what": f"window {a}..{b}: {lab} ({b - a + 1} of {len(sweep)} apertures)", "label": lab})
    count = {}
    for _, _, lab in sweep:
        count[lab] = count.get(lab, 0) + 1
    major = max(count, key=count.get)
    f.append({"what": f"majority verdict '{major}' holds at {count[major] / len(sweep):.0%} of window sizes"})
    return view(NAME, "series", f, f"{stat}: {len(flips)} flips across windows {lo}..{hi}" +
                (f", first at w={flips[0]}" if flips else " - the verdict does not depend on the window"),
                flips=flips, majority=major, agreement=round(count[major] / len(sweep), 4), stat=stat)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe momentum: w=1 down (110.2 -> 109.8) flips to up at w=2"] = p["stats"]["flips"][0] == 2 and p["findings"][0]["label"] == "down"
    ok["probe momentum: majority verdict is up"] = p["stats"]["majority"] == "up"
    ramp = [float(i) for i in range(40)]
    ok["planted ramp: zero flips for momentum and trend"] = apply(ramp)["stats"]["flips"] == [] and apply(ramp, stat="trend")["stats"]["flips"] == []
    v = [100.0 - i for i in range(20)] + [80.0 + 3 * i for i in range(6)]
    q = apply(v)
    ok["planted V: short windows say up, long windows say down"] = q["findings"][0]["label"] == "up" and q["findings"][-2]["label"] == "down"
    ok["autocorr stat runs and labels trending/reverting"] = apply(PROBES["series"], stat="autocorr")["stats"]["majority"] in ("trending", "reverting")
    try:
        apply(PROBES["series"], stat="vibes")
        ok["planted bad input (unknown stat) is refused"] = False
    except ValueError:
        ok["planted bad input (unknown stat) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
