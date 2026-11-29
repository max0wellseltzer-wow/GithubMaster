"""rewind - play a series backwards and test time asymmetry via the skew of its differences (backs the rewind skill).

Played backwards, every step changes sign, so the skew of the differences flips sign too. A time-reversible process
looks the same both ways (skew near 0); a market that grinds up and crashes down has negative forward skew - its
rewind grinds DOWN and crashes UP. The lens reports the skew of 1-, 2- and 4-step differences forward and reversed,
the mean length of up runs versus down runs, and a p-value against a sign-flip null (each step's sign randomised,
magnitudes kept; seeded). Skew is fragile to one huge step - that step is named.

    python rewind.py prices.csv
    python rewind.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, diff, mean  # noqa: E402

KINDS = {"series"}


def skew(v):
    if len(v) < 3:
        return 0.0
    m = mean(v)
    m2 = sum((a - m) ** 2 for a in v) / len(v)
    return 0.0 if m2 == 0 else (sum((a - m) ** 3 for a in v) / len(v)) / m2 ** 1.5


def runs(d):
    up, dn, cur, sgn = [], [], 0, 0
    for v in d + [0.0]:
        s = (v > 0) - (v < 0)
        if s == sgn and s != 0:
            cur += 1
            continue
        if sgn:
            (up if sgn > 0 else dn).append(cur)
        sgn, cur = s, 1
    return (mean(up) if up else 0.0), (mean(dn) if dn else 0.0)


def apply(subject, kind=None, reps=400, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"rewind reads a series, not {kind}")
    if len(x) < 8:
        raise ValueError("rewind needs at least 8 points")
    scale = "levels"
    if min(x) > 0 and max(x) / min(x) > 2:             # a price that multiplied: steps are percent-like
        x, scale = [math.log(v) for v in x], "log"
    d = diff(x)
    back = diff(x[::-1])
    lags = [k for k in (1, 2, 4) if len(x) > 2 * k + 2]
    fw = {k: skew([x[i + k] - x[i] for i in range(len(x) - k)]) for k in lags}
    s1 = fw[1]
    rng = random.Random("rewind/null")
    null = [skew([v if rng.random() < 0.5 else -v for v in d]) for _ in range(int(reps))]
    p = (1 + sum(abs(z) >= abs(s1) for z in null)) / (len(null) + 1)
    up_len, dn_len = runs(d)
    big = max(range(len(d)), key=lambda i: abs(d[i]))
    if s1 < 0:
        story = "forward it creeps up and falls fast; rewound it creeps down and jumps up"
    else:
        story = "forward it creeps down and jumps up; rewound it creeps up and falls fast"
    verdict = "TIME-ASYMMETRIC" if p < 0.05 else "no asymmetry beyond the sign-flip null"
    f = [{"what": f"{verdict} ({scale} steps): lag-1 skew forward {s1:+.3f}, rewound {skew(back):+.3f}, sign-flip null p={p:.3f}",
          "test": "skew"},
         *[{"what": f"lag-{k} difference skew {fw[k]:+.3f} forward / {-fw[k]:+.3f} rewound", "test": f"lag{k}"}
           for k in lags[1:]],
         {"what": f"run lengths: up runs average {up_len:.2f} bars, down runs {dn_len:.2f} bars "
                  f"({'slow up / fast down' if up_len > dn_len else 'slow down / fast up' if dn_len > up_len else 'balanced'})",
          "test": "runs"},
         {"what": f"largest single step {d[big]:+.4g} at bar {big} - skew without it {skew(d[:big] + d[big + 1:]):+.3f}",
          "test": "fragility"}]
    summary = f"{verdict}; {story}" if p < 0.05 else f"{verdict} (lag-1 skew {s1:+.3f}, p={p:.3f})"
    return view("rewind", kind, f, summary, skew_forward=round(s1, 4), skew_rewound=round(skew(back), 4),
                p_value=round(p, 4), up_run=round(up_len, 3), down_run=round(dn_len, 3), scale=scale)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: the 105 -> 98.2 drop makes forward skew negative"] = v["stats"]["skew_forward"] < 0
    ok["probe: rewound skew is exactly the negative"] = abs(v["stats"]["skew_forward"] + v["stats"]["skew_rewound"]) < 1e-9
    rng = random.Random("rewind/selftest")
    saw, lvl = [], 0.0
    for t in range(200):
        lvl += -9.0 if t % 10 == 9 else 1.0
        saw.append(lvl + rng.gauss(0, 0.1))
    p = apply(saw)
    ok["planted sawtooth (slow up, crash down) is time-asymmetric, p < 0.05"] = (
        p["stats"]["skew_forward"] < -1 and p["stats"]["p_value"] < 0.05)
    ok["planted sawtooth: up runs longer than down runs"] = p["stats"]["up_run"] > p["stats"]["down_run"]
    sym = [rng.gauss(0, 1) for _ in range(300)]
    walk = [sum(sym[:i + 1]) for i in range(300)]
    ok["planted gaussian walk: no asymmetry"] = apply(walk)["stats"]["p_value"] > 0.05
    ok["skew of a symmetric set is 0; a 10x price is read on log steps"] = (
        abs(skew([-2, -1, 0, 1, 2])) < 1e-12 and apply([1.0 * 1.4 ** t for t in range(10)])["stats"]["scale"] == "log")
    try:
        apply("not a series at all")
        ok["planted bad input (text) refused"] = False
    except ValueError:
        ok["planted bad input (text) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("rewind", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
