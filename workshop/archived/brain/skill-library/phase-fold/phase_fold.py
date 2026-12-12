"""phase-fold - fold a series on a period and overlay every cycle into one average shape (backs the phase-fold skill).

Removes the straight-line trend, then stacks the series cycle on cycle at period P: the mean and spread at each
phase is the average cycle shape, its peak and trough phases say WHEN in the cycle things happen, and R-squared
says how much of the detrended variance the shape explains. With no period given it scans 2..max_period and keeps
the best F statistic - and, because a scan always finds a best, it pays the selection cost: the same scan on
seeded shuffles of the series gives a scan p-value. Linear detrending only; one period at a time.

    python phase_fold.py hourly.csv --opt period=24
    python phase_fold.py --selftest
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, mean, sd  # noqa: E402

KINDS = {"series"}


def detrend(x):
    n = len(x)
    mt, my = (n - 1) / 2, mean(x)
    den = sum((t - mt) ** 2 for t in range(n))
    b = sum((t - mt) * (v - my) for t, v in enumerate(x)) / den
    return [v - (my + b * (t - mt)) for t, v in enumerate(x)]


def fold(r, p):
    """(phase means, phase lists, R^2, F) of residuals r at period p."""
    groups = [r[i::p] for i in range(p)]
    means = [mean(g) for g in groups]
    tot = sum(v * v for v in r) - len(r) * mean(r) ** 2
    between = sum(len(g) * (m - mean(r)) ** 2 for g, m in zip(groups, means))
    r2 = between / tot if tot > 0 else 0.0
    dfw = len(r) - p
    f = (r2 / (p - 1)) / ((1 - r2) / dfw) if r2 < 1 and dfw > 0 else float("inf")
    return means, groups, r2, f


def scan(r, maxp):
    return max(((p, fold(r, p)[3]) for p in range(2, maxp + 1)), key=lambda pf: pf[1])


def apply(subject, kind=None, period=None, max_period=48, reps=30, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"phase-fold reads a series, not {kind}")
    if len(x) < 8:
        raise ValueError("phase-fold needs at least 8 points")
    r = detrend(x)
    maxp = max(2, min(int(max_period), len(x) // 3))
    scan_p = None
    if period:
        p = int(period)
        if not 2 <= p <= len(x) // 2:
            raise ValueError(f"period {p} needs 2 <= period <= n/2 = {len(x) // 2}")
    else:
        p, best_f = scan(r, maxp)
        rng = random.Random("phase-fold/null")
        hits = 0
        for _ in range(int(reps)):
            s = r[:]
            rng.shuffle(s)
            hits += scan(s, maxp)[1] >= best_f
        scan_p = (1 + hits) / (int(reps) + 1)
    means, groups, r2, f = fold(r, p)
    pk, tr = max(range(p), key=lambda i: means[i]), min(range(p), key=lambda i: means[i])
    amp = means[pk] - means[tr]
    resid_sd = sd([v - means[i % p] for i, v in enumerate(r)])
    findings = [{"what": f"phase {i:>2}: mean {m:+.4g} (sd {sd(g):.3g}, {len(g)} cycles)" + (
                 "  <- PEAK" if i == pk else "  <- TROUGH" if i == tr else ""), "phase": i, "mean": round(m, 6)}
                for i, (m, g) in enumerate(zip(means, groups))]
    tag = "chosen" if period else f"scanned 2..{maxp}, scan p={scan_p:.3f}"
    findings.insert(0, {"what": f"FOLD period {p} ({tag}): {len(x) / p:.1f} cycles, R^2 {r2:.2f}, F {f:.2f}; "
                                f"shape amplitude {amp:.4g} vs residual sd {resid_sd:.4g}", "phase": -1, "mean": None})
    real = (scan_p is None or scan_p < 0.05) and amp > resid_sd
    summary = (f"period {p}: peak at phase {pk}, trough at phase {tr}, amplitude {amp:.4g}, R^2 {r2:.2f} - " +
               ("a cycle shape stands out of the noise" if real else "no cycle shape beyond what a scan of noise finds"))
    return view("phase-fold", kind, findings, summary, period=p, r2=round(r2, 4), F=round(f, 3), peak=pk,
                trough=tr, amplitude=round(amp, 6), scan_p=None if scan_p is None else round(scan_p, 4), real=real)


def _selftest() -> bool:
    import math
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: a scan runs and pays its selection cost"] = v["stats"]["scan_p"] is not None
    ok["probe: 24 bars cannot fold beyond period 8"] = 2 <= v["stats"]["period"] <= 8
    rng = random.Random("phase-fold/selftest")
    wave = [0.05 * t + 2 * math.sin(2 * math.pi * t / 7) + rng.gauss(0, 0.5) for t in range(140)]
    p = apply(wave, max_period=20)
    ok["planted sine of period 7 under trend+noise: scan finds 7"] = p["stats"]["period"] == 7
    ok["planted sine: scan p < 0.05 and real"] = p["stats"]["scan_p"] < 0.05 and p["stats"]["real"]
    ok["planted sine: peak near phase 2 (sin peaks at 7/4)"] = p["stats"]["peak"] in (1, 2)
    noise = [rng.gauss(0, 1) for _ in range(140)]
    ok["planted pure noise: no real cycle"] = apply(noise, max_period=20)["stats"]["real"] is False
    try:
        apply(PROBES["series"], period=20)
        ok["planted bad input (period > n/2) refused"] = False
    except ValueError:
        ok["planted bad input (period > n/2) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("phase-fold", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
