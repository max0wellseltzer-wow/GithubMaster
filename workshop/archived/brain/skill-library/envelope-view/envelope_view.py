"""envelope-view - the amplitude envelope of a series' swings around its trend (backs envelope-view).

    python envelope_view.py --selftest
    python envelope_view.py <series file> [--opt window=8] [--json]
Trend = centered moving average over `window` bars (shrinking at the ends). Residual = value - trend. Envelope at
each bar = half the range (max - min) of the residual over the trailing `window` bars - the swing amplitude.
Reports: the amplitude slope per bar (WIDENING / NARROWING / steady when the late-half to early-half ratio is within
0.8-1.25), where the envelope widened and narrowed fastest, and the current amplitude against its median, also as a
percent of the trend level.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, median, report, run_cli, slope, view  # noqa: E402

NAME = "envelope-view"


def envelope(x, w):
    h = w // 2
    trend = [mean(x[max(0, i - h):i + h + 1]) for i in range(len(x))]
    res = [a - b for a, b in zip(x, trend)]
    amp = [(max(res[max(0, i - w + 1):i + 1]) - min(res[max(0, i - w + 1):i + 1])) / 2 for i in range(len(x))]
    return trend, res, amp


def apply(subject, kind=None, window: float = 0, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    if len(x) < 8:
        raise ValueError(f"{NAME} needs >= 8 points")
    w = int(window) or max(4, len(x) // 8)
    trend, res, amp = envelope(x, w)
    a = amp[w - 1:]  # skip the warm-up bars
    half = len(a) // 2
    early, late = mean(a[:half] or a), mean(a[half:])
    ratio = late / early if early else float("inf")
    shape = "WIDENING" if ratio > 1.25 else "NARROWING" if ratio < 0.8 else "steady"
    s = slope(a) if len(a) >= 2 else 0.0
    chg = [(amp[i] - amp[i - w], i) for i in range(2 * w - 1, len(x))]
    f = [{"what": f"envelope {shape}: late-half amplitude {late:.4g} vs early {early:.4g} (x{ratio:.2f}), slope {s:+.4g}/bar",
          "shape": shape, "ratio": round(ratio, 3)}]
    if chg:
        up, dn = max(chg), min(chg)
        if up[0] > 0:
            f.append({"what": f"widened fastest into bar {up[1]}: amplitude +{up[0]:.4g} over {w} bars", "bar": up[1]})
        if dn[0] < 0:
            f.append({"what": f"narrowed fastest into bar {dn[1]}: amplitude {dn[0]:.4g} over {w} bars", "bar": dn[1]})
    med = median(a)
    lvl = abs(trend[-1]) or 1.0
    f.append({"what": f"now: amplitude {amp[-1]:.4g} ({amp[-1] / lvl:.2%} of the trend level) vs median {med:.4g} "
                      f"- {'wide' if amp[-1] > 1.5 * med else 'tight' if amp[-1] < 0.67 * med else 'typical'}"})
    peak = max(range(w - 1, len(x)), key=lambda i: amp[i])
    f.append({"what": f"widest swing band at bar {peak}: +/-{amp[peak]:.4g} around trend {trend[peak]:.4g}", "bar": peak})
    return view(NAME, "series", f, f"swings {shape.lower()} around a {w}-bar trend; amplitude now {amp[-1]:.4g}, median {med:.4g}",
                window=w, shape=shape, amp_now=round(amp[-1], 6), amp_median=round(med, 6), ratio=round(ratio, 3))


def _selftest() -> bool:
    import math
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: window is 4 and the widest band sits at the crash (bars 7-11)"] = (
        p["stats"]["window"] == 4 and 7 <= p["findings"][-1]["bar"] <= 11)
    ok["probe: the shape is NARROWING after the crash calms"] = p["stats"]["shape"] == "NARROWING"
    grow = [100 + 0.1 * i + (1 + i / 10) * math.sin(i) for i in range(120)]
    g = apply(grow, window=12)
    ok["planted growing oscillation is WIDENING with positive slope"] = g["stats"]["shape"] == "WIDENING" and "+" in g["findings"][0]["what"].split("slope ")[1]
    shrink = [100 + 5 * math.exp(-i / 30) * math.sin(i) for i in range(120)]
    ok["planted damped oscillation is NARROWING"] = apply(shrink, window=12)["stats"]["shape"] == "NARROWING"
    steady = [100 + 2 * math.sin(i) for i in range(120)]
    st = apply(steady, window=12)
    ok["planted constant oscillation is steady with amplitude near 2"] = st["stats"]["shape"] == "steady" and abs(st["stats"]["amp_median"] - 2) < 0.4
    try:
        apply("not a series", kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
