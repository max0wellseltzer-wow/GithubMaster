"""tilt-shift - keep the middle of a series sharp, blur or cut both ends, and test whether the conclusion needs the endpoints.

    python tilt_shift.py --selftest
    python tilt_shift.py <file|series> [--opt trim=0.15] [--json]
Backs the tilt-shift skill. Conclusion = OLS slope sign/size and mean step; endpoint-dependent if a trimmed view flips the
slope sign or moves it by more than half.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, view  # noqa: E402

NAME = "tilt-shift"


def slope(y: list) -> float:
    n = len(y)
    mx, my = (n - 1) / 2, mean(y)
    den = sum((i - mx) ** 2 for i in range(n))
    return 0.0 if den == 0 else sum((i - mx) * (v - my) for i, v in enumerate(y)) / den


def apply(subject, kind=None, trim=0.15, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"tilt-shift reads a series, not {k}")
    trim = float(trim)
    if not 0 < trim < 0.4:
        raise ValueError("trim must be between 0 and 0.4")
    n = len(x)
    c = max(1, int(n * trim))
    if n - 2 * c < 4:
        raise ValueError("tilt-shift needs a longer series for this trim")
    head, tail = x[:c], x[-c:]
    blurred = [mean(head)] * c + x[c:-c] + [mean(tail)] * c
    views = {"full": x, "middle only": x[c:-c], "no head": x[c:], "no tail": x[:-c], "ends blurred": blurred}
    base = slope(x)
    f, flips = [], []
    for name, y in views.items():
        s, ms = slope(y), mean(diff(y))
        change = (s - base) / abs(base) if base else 0.0
        flag = ""
        if name != "full" and ((s > 0) != (base > 0) or abs(change) > 0.5):
            flag = "  <- conclusion moves"
            flips.append(name)
        f.append({"what": f"{name:13s} n={len(y):3d} slope {s:+.4g}/bar ({change:+.0%} vs full), mean step {ms:+.4g}{flag}",
                  "view": name, "slope": s})
    end_share = ((x[c] - x[0]) + (x[-1] - x[-c - 1])) / (x[-1] - x[0]) if x[-1] != x[0] else 0.0
    f.append({"what": f"the two {c}-bar ends carry {end_share:.0%} of the net move"})
    verdict = "ENDPOINT-DEPENDENT" if flips else "robust to the endpoints"
    return view(NAME, "series", f, f"{verdict}: trimming {c} bars per end " +
                (f"moves the slope in {', '.join(flips)}" if flips else "keeps the slope within 50%"),
                cut=c, flips=flips, end_share=round(end_share, 4), base_slope=base)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: 3 bars cut per end (24 x 0.15)"] = p["stats"]["cut"] == 3
    ok["probe: every view keeps a positive slope"] = all(d["slope"] > 0 for d in p["findings"] if "slope" in d)
    ok["slope() matches a hand line y=2i+1"] = abs(slope([2.0 * i + 1 for i in range(10)]) - 2) < 1e-12
    planted = [90.0, 92.0, 95.0] + [100.0 + (i % 2) * 0.5 for i in range(20)] + [106.0, 108.0, 110.0]
    q = apply(planted)
    ok["planted flat middle with dragged ends is ENDPOINT-DEPENDENT"] = "middle only" in q["stats"]["flips"]
    ok["planted: the ends carry most of the net move"] = q["stats"]["end_share"] > 0.5
    try:
        apply([1.0, 2.0, 3.0, 4.0, 5.0])
        ok["planted bad input (too short to trim) is refused"] = False
    except ValueError:
        ok["planted bad input (too short to trim) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
