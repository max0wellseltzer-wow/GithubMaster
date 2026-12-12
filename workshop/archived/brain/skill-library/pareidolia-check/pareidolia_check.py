"""pareidolia-check - how often shuffled noise shows the same chart 'faces' as the real series (backs pareidolia-check).

    python pareidolia_check.py --selftest
    python pareidolia_check.py <series file> [--opt shuffles=200] [--json]
Four face detectors run on the real series and on `shuffles` seeded permutations of its moves (same moves, order
destroyed, rebuilt from the first value):
  streak       runs of >= 4 moves the same way
  double-top   two local highs within 1% of each other, 3-30 bars apart, with a dip of >= 2% between
  breakout     closes above the prior 10-bar high
  v-reversal   a one-bar drop of >= 2 move-sd, half recovered within the next 4 bars
For each detector: the real count, the shuffle mean, p = share of shuffles with as many faces, and the false-face
rate = share of shuffles showing at least one. p > 0.2 means the face is what noise of this volatility draws anyway.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, sd, view  # noqa: E402

NAME = "pareidolia-check"


def streaks(x, k=4):
    d, n, run, prev = diff(x), 0, 0, 0
    for v in d:
        s = (v > 0) - (v < 0)
        run = run + 1 if s and s == prev else (1 if s else 0)
        prev = s
        n += run == k
    return n


def double_tops(x):
    peaks = [i for i in range(1, len(x) - 1) if x[i] > x[i - 1] and x[i] >= x[i + 1]]
    n = 0
    for a_i, a in enumerate(peaks):
        for b in peaks[a_i + 1:]:
            if b - a > 30:
                break
            if b - a >= 3 and abs(x[a] - x[b]) <= 0.01 * abs(x[a]) and min(x[a:b]) <= 0.98 * min(x[a], x[b]):
                n += 1
                break
    return n


def breakouts(x, w=10):
    return sum(1 for i in range(w, len(x)) if x[i] > max(x[i - w:i]))


def v_reversals(x):
    d = diff(x)
    s = sd(d) or 1.0
    return sum(1 for i, v in enumerate(d) if v <= -2 * s and i + 2 < len(x)
               and max(x[i + 2:i + 6]) >= x[i + 1] + 0.5 * (x[i] - x[i + 1]))


DETECTORS = {"streak": streaks, "double-top": double_tops, "breakout": breakouts, "v-reversal": v_reversals}


def apply(subject, kind=None, shuffles: float = 200, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    if len(x) < 12:
        raise ValueError(f"{NAME} needs >= 12 points")
    rng = random.Random(f"{NAME}/{len(x)}/{x[0]}/{x[-1]}")
    d = diff(x)
    real = {n: fn(x) for n, fn in DETECTORS.items()}
    sims = {n: [] for n in DETECTORS}
    for _ in range(int(shuffles)):
        dd = d[:]
        rng.shuffle(dd)
        path = [x[0]]
        for v in dd:
            path.append(path[-1] + v)
        for n, fn in DETECTORS.items():
            sims[n].append(fn(path))
    f, faces_in_clouds = [], 0
    for n in DETECTORS:
        s = sims[n]
        p = sum(v >= real[n] for v in s) / len(s)
        rate = sum(v > 0 for v in s) / len(s)
        verdict = ("no face seen" if real[n] == 0 else "FACE IN THE CLOUDS (noise draws it)" if p > 0.2
                   else "unusual for noise" if p < 0.05 else "weak")
        faces_in_clouds += real[n] > 0 and p > 0.2
        f.append({"what": f"{n}: real {real[n]} vs shuffled mean {mean(s):.2f}; p {p:.2f}; noise shows one {rate:.0%} of the time - {verdict}",
                  "detector": n, "real": real[n], "shuffle_mean": round(mean(s), 3), "p": round(p, 3),
                  "false_face_rate": round(rate, 3), "verdict": verdict})
    seen = sum(real[n] > 0 for n in DETECTORS)
    return view(NAME, "series", f, f"{seen} of {len(DETECTORS)} face detectors fire on the real series; "
                f"{faces_in_clouds} of them are faces in the clouds over {int(shuffles)} shuffles",
                shuffles=int(shuffles), faces_in_clouds=faces_in_clouds)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"], kind="series")
    by = {d["detector"]: d for d in p["findings"]}
    ok["probe: every detector reports real count, shuffle mean, p and false-face rate"] = set(by) == set(DETECTORS) and all(
        0 <= d["p"] <= 1 and 0 <= d["false_face_rate"] <= 1 for d in by.values())
    ok["probe: the 7-bar drop is a v-reversal on the real series"] = by["v-reversal"]["real"] >= 1
    ok["detectors agree with hand counts"] = (streaks([1, 2, 3, 4, 5, 4]) == 1 and double_tops([1, 5, 3, 3, 4.98, 2]) == 1
                                              and breakouts(list(range(12))) == 2)
    rng = random.Random(f"{NAME}/selftest")
    noise = [100.0]
    for _ in range(150):
        noise.append(noise[-1] + rng.gauss(0, 1))
    q = apply(noise, shuffles=100)
    ok["planted pure random walk: streaks are faces in the clouds"] = {d["detector"]: d for d in q["findings"]}["streak"]["p"] > 0.05
    trend = [100 + i + (0.3 if i % 7 == 0 else 0) for i in range(60)]
    t = apply(trend, shuffles=100)
    ok["planted steady trend: breakouts fire on almost every bar"] = (
        {d["detector"]: d for d in t["findings"]}["breakout"]["real"] >= 40)
    ok["same input gives the same answer (seeded)"] = apply(PROBES["series"])["findings"] == p["findings"]
    try:
        apply("a few words of text", kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
