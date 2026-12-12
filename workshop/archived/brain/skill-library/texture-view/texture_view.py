"""texture-view - feel a series' surface: roughness per window, smooth / grainy / rough (backs texture-view).

    python texture_view.py --selftest
    python texture_view.py <series file> [--opt window=8] [--json]
Per window: roughness = mean|second difference| / mean|first difference|. A steady trend scores near 0 (moves
alike), independent moves (a random walk) score near sqrt(2) = 1.41, a zigzag that reverses every bar scores near 2.
Also the high-frequency share hf = sum(d2^2) / (2 sum(d1^2)) = 1 - lag-1 autocorrelation of the moves (0 smooth,
1 white, 2 anti-persistent). Labels: smooth < 1.0 <= grainy < 1.6 <= rough. Windows overlap by half.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, view  # noqa: E402

NAME = "texture-view"


def roughness(x):
    d1, d2 = diff(x), diff(diff(x))
    a = mean([abs(v) for v in d1])
    if a == 0:
        return 0.0, 0.0
    s1 = sum(v * v for v in d1)
    return mean([abs(v) for v in d2]) / a, sum(v * v for v in d2) / (2 * s1)


def label(r):
    return "smooth" if r < 1.0 else "grainy" if r < 1.6 else "rough"


def apply(subject, kind=None, window: float = 0, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    if len(x) < 6:
        raise ValueError(f"{NAME} needs >= 6 points")
    w = int(window) or max(6, len(x) // 6)
    w = min(w, len(x))
    step = max(1, w // 2)
    wins = []
    for a in range(0, len(x) - w + 1, step):
        r, hf = roughness(x[a:a + w])
        wins.append({"start": a, "end": a + w - 1, "roughness": round(r, 3), "hf": round(hf, 3), "label": label(r)})
    R, HF = roughness(x)
    f = [{"what": f"bars {d['start']}-{d['end']}: {d['label']} (roughness {d['roughness']:.2f}, hf {d['hf']:.2f})", **d} for d in wins]
    rough = max(wins, key=lambda d: d["roughness"])
    smooth = min(wins, key=lambda d: d["roughness"])
    counts = {l: sum(d["label"] == l for d in wins) for l in ("smooth", "grainy", "rough")}
    return view(NAME, "series", f, f"overall {label(R)} (roughness {R:.2f} vs random-walk {math.sqrt(2):.2f}); "
                f"roughest bars {rough['start']}-{rough['end']} ({rough['roughness']:.2f}), smoothest "
                f"{smooth['start']}-{smooth['end']} ({smooth['roughness']:.2f})",
                overall=round(R, 3), hf=round(HF, 3), window=w, **counts)


def _selftest() -> bool:
    import random
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: windows of 6 overlapping by 3 cover the 24 bars"] = p["stats"]["window"] == 6 and len(p["findings"]) == 7
    ok["probe: every window carries a label and a roughness"] = all(d["label"] in ("smooth", "grainy", "rough") for d in p["findings"])
    rng = random.Random(f"{NAME}/selftest")
    trend = [i + rng.gauss(0, 0.05) for i in range(60)]
    zig = [(-1) ** i + rng.gauss(0, 0.05) for i in range(60)]
    walk = [0.0]
    for _ in range(3000):
        walk.append(walk[-1] + rng.gauss(0, 1))
    ok["planted steady trend is smooth"] = apply(trend)["stats"]["overall"] < 0.3
    ok["planted zigzag is rough near 2"] = abs(apply(zig)["stats"]["overall"] - 2) < 0.15
    ok["planted random walk is grainy near sqrt(2) with hf near 1"] = (
        abs(apply(walk)["stats"]["overall"] - math.sqrt(2)) < 0.08 and abs(apply(walk)["stats"]["hf"] - 1) < 0.1)
    mixed = trend[:30] + [30 + v for v in zig[:30]]
    m = apply(mixed, window=10)
    ok["planted trend-then-zigzag: roughest window is in the zigzag half"] = (
        max(m["findings"], key=lambda d: d["roughness"])["start"] >= 25 and m["findings"][0]["label"] == "smooth")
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
