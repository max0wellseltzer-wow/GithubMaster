"""heat_shimmer - jiggle a series with small seeded noise and list the features that shimmer (backs heat-shimmer).

The noise is Gaussian with sd = scale x a robust step size (1.4826 x MAD of the bar-to-bar changes), default
scale 0.25, i.e. a quarter of a typical move, about what a vendor revision does. Over `trials` noisy copies
(default 60) the lens recomputes seven features and reports how often each equals its value on the clean series:
peak bar, trough bar, max-drawdown peak and trough bars, trend sign, local-peak count and mean-crossing count.
A feature under 80% agreement shimmers: do not build a conclusion on it.

    python heat_shimmer.py <series.csv|numbers> [--opt scale=0.25] [--opt trials=60] [--json]
    python heat_shimmer.py --selftest
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mad, mean, report, run_cli, view  # noqa: E402

KINDS = {"series"}


def features(x):
    n = len(x)
    tm, xm = (n - 1) / 2, mean(x)
    slope = sum((i - tm) * (v - xm) for i, v in enumerate(x))
    pk, best, dd = 0, (0, 0), 0.0
    for i, v in enumerate(x):
        if v > x[pk]:
            pk = i
        if x[pk] - v > dd:
            dd, best = x[pk] - v, (pk, i)
    peaks = sum(1 for i in range(1, n - 1) if x[i] > x[i - 1] and x[i] > x[i + 1])
    cross = sum(1 for a, b in zip(x, x[1:]) if (a - xm) * (b - xm) < 0)
    return {"peak bar": max(range(n), key=lambda i: x[i]), "trough bar": min(range(n), key=lambda i: x[i]),
            "max-drawdown peak bar": best[0], "max-drawdown trough bar": best[1],
            "trend sign": (slope > 0) - (slope < 0), "local-peak count": peaks, "mean-crossing count": cross}


def apply(subject, kind=None, scale=0.25, trials=60, seed="heat-shimmer", **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 5:
        raise ValueError(f"heat-shimmer reads a series of 5+ values, not {k}")
    step = 1.4826 * mad(diff(x)) or mean([abs(d) for d in diff(x)]) or 1.0
    sig = float(scale) * step
    rng = random.Random(str(seed))
    base = features(x)
    agree = {f: 0 for f in base}
    for _ in range(int(trials)):
        f = features([v + rng.gauss(0, sig) for v in x])
        for name in base:
            agree[name] += f[name] == base[name]
    findings = []
    for name, c in sorted(agree.items(), key=lambda kv: kv[1]):
        st = c / int(trials)
        findings.append({"what": f"{'SHIMMERS' if st < 0.8 else 'solid   '} {name} = {base[name]} holds in {st:.0%} "
                                 f"of {int(trials)} noisy copies", "feature": name, "value": base[name],
                         "stability": round(st, 3), "shimmers": st < 0.8})
    sh = [f["feature"] for f in findings if f["shimmers"]]
    return view("heat-shimmer", k, findings, f"{len(sh)} of {len(base)} features shimmer under noise sd {sig:.3g} "
                f"({scale} x step)" + (f": {', '.join(sh)}" if sh else ""), noise_sd=round(sig, 6), shimmering=sh)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    st = {f["feature"]: f["stability"] for f in v["findings"]}
    ok["probe: the uptrend's sign is solid (100%)"] = st["trend sign"] == 1.0
    ok["probe: 7 features scored"] = len(st) == 7
    twin = [100.0, 104.0, 110.0, 104.0, 100.0, 104.0, 109.98, 104.0, 100.0]
    t = apply(twin)
    ok["planted: two near-equal peaks make the peak bar shimmer"] = "peak bar" in t["stats"]["shimmering"]
    ramp = [float(i * 10) for i in range(12)]
    ok["planted: a clean ramp has a solid peak bar"] = "peak bar" not in apply(ramp)["stats"]["shimmering"]
    ok["seeded: two runs are identical"] = apply(twin) == apply(twin)
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("heat-shimmer", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
