"""stretch_axis - redraw a series under three y-axis ranges and measure the visual impression (backs stretch-axis).

The chart is a square: the x-axis spans the bars, the y-axis spans a chosen range. Three ranges are compared:
  tight   [min, max]                       (the default of most charting tools)
  zero    [min(0,min), max(0,max)]        (a zero-based axis)
  padded  the tight range widened to 3x   (a calm, zoomed-out axis)
For each the lens computes the apparent slope angle (least-squares rise over the chart width, in degrees), the max
drawdown as a share of chart height, and the typical bar move as a share of chart height. The headline is the
steepest/flattest angle ratio: the same data, a different feeling.

    python stretch_axis.py <series.csv|numbers> [--json]
    python stretch_axis.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, view  # noqa: E402

KINDS = {"series"}


def _slope(x):
    n = len(x)
    tm, xm = (n - 1) / 2, mean(x)
    return sum((i - tm) * (v - xm) for i, v in enumerate(x)) / sum((i - tm) ** 2 for i in range(n))


def apply(subject, kind=None, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 3:
        raise ValueError(f"stretch-axis reads a series of 3+ values, not {k}")
    lo, hi = min(x), max(x)
    if hi == lo:
        raise ValueError("a constant series has no axis range to stretch")
    rise = _slope(x) * (len(x) - 1)
    peak, dd = x[0], 0.0
    for v in x:
        peak = max(peak, v)
        dd = max(dd, peak - v)
    move = mean([abs(d) for d in diff(x)])
    mid, rng = (lo + hi) / 2, hi - lo
    axes = {"tight": (lo, hi), "zero": (min(0.0, lo), max(0.0, hi)), "padded": (mid - 1.5 * rng, mid + 1.5 * rng)}
    findings = []
    for name, (a, b) in axes.items():
        h = b - a
        ang = math.degrees(math.atan(rise / h))
        findings.append({"what": f"{name} axis [{a:.4g}, {b:.4g}]: trend climbs {ang:+.1f} deg, max drawdown fills "
                                 f"{dd / h:.0%} of the height, a typical bar moves {move / h:.1%}",
                         "axis": name, "lo": a, "hi": b, "angle_deg": round(ang, 2),
                         "dd_height": round(dd / h, 4), "bar_height": round(move / h, 5)})
    angs = [abs(f["angle_deg"]) for f in findings]
    ratio = max(angs) / min(angs) if min(angs) > 0 else float("inf")
    steep = max(findings, key=lambda f: abs(f["angle_deg"]))["axis"]
    flat = min(findings, key=lambda f: abs(f["angle_deg"]))["axis"]
    return view("stretch-axis", k, findings, f"the {steep} axis looks {ratio:.1f}x steeper than the {flat} axis; "
                f"drawdown height ranges {min(f['dd_height'] for f in findings):.0%}-{max(f['dd_height'] for f in findings):.0%}",
                steepness_ratio=round(ratio, 2), steepest=steep, flattest=flat)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: the tight axis is the steepest, the zero axis the flattest"] = (
        v["stats"]["steepest"] == "tight" and v["stats"]["flattest"] == "zero")
    ok["probe: 3 axes reported"] = [f["axis"] for f in v["findings"]] == ["tight", "zero", "padded"]
    ramp = [100.0, 100.5, 101.0]
    r = {f["axis"]: f["angle_deg"] for f in apply(ramp)["findings"]}
    ok["planted ramp 100->101: tight 45.0, padded 18.4, zero 0.6 deg"] = (
        r["tight"] == 45.0 and r["padded"] == 18.43 and r["zero"] == 0.57)
    dd = apply([10.0, 20.0, 10.0, 20.0])
    ok["planted: a full-range drop fills 100% of the tight height"] = dd["findings"][0]["dd_height"] == 1.0
    down = apply([5.0, 4.0, 3.0, 2.0])
    ok["planted: a falling series gets a negative angle"] = down["findings"][0]["angle_deg"] < 0
    try:
        apply([3.0, 3.0, 3.0])
        ok["planted bad input (constant series) is refused"] = False
    except ValueError:
        ok["planted bad input (constant series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("stretch-axis", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
