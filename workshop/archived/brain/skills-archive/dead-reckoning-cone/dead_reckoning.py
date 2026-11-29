"""dead-reckoning-cone: walk a forward record against the cone its own registration predicted.

A navigator without a fix predicts position from declared speed and heading; the fix shows the error. Here the
declared speed is the registered per-step expected return mu and its per-step volatility sigma. After k steps the
cumulative return should sit near k*mu with spread sigma*sqrt(k). For every step the tool reports
  z_reg  = (cum_k - k*mu) / (sigma*sqrt(k))    distance from the registered course
  z_zero = cum_k / (sigma*sqrt(k))             distance from a zero-edge course
the first step |z_reg| leaves the band (BELOW-COURSE / ABOVE-COURSE), and - because a path watched at every step
crosses a 2-sigma band far more often than 5% - the chance that a path drawn from the registered model itself
leaves the band within the same number of steps (seeded Monte Carlo), so an exit is read against that.
Verdict: ON-COURSE, BELOW-COURSE, ABOVE-COURSE; plus INDISTINGUISHABLE-FROM-ZERO when the last |z_zero| < band.
Read-only. Exit 0 on course, 1 off course, 2 refused (sigma <= 0, empty record, non-finite value).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path


class Refused(ValueError):
    pass


def walk(rets, mu, sigma, band=2.0):
    if sigma <= 0:
        raise Refused("sigma must be > 0")
    if not rets:
        raise Refused("empty record")
    if any(not math.isfinite(r) for r in rets):
        raise Refused("non-finite return")
    cum, steps, first = 0.0, [], None
    for k, r in enumerate(rets, 1):
        cum += r
        s = sigma * math.sqrt(k)
        zr, z0 = (cum - k * mu) / s, cum / s
        steps.append((k, cum, zr, z0))
        if first is None and abs(zr) > band:
            first = (k, "BELOW-COURSE" if zr < 0 else "ABOVE-COURSE")
    return steps, first


def exit_prob(n, band, sims=2000, seed=1):
    """P(a path from the registered model leaves |z| > band within n steps). Model-free of mu, sigma (standardised)."""
    rng = random.Random(seed)
    hits = 0
    for _ in range(sims):
        cum = 0.0
        for k in range(1, n + 1):
            cum += rng.gauss(0.0, 1.0)
            if abs(cum) > band * math.sqrt(k):
                hits += 1
                break
    return hits / sims


def report(rets, mu, sigma, band=2.0, sims=2000, seed=1):
    steps, first = walk(rets, mu, sigma, band)
    k, cum, zr, z0 = steps[-1]
    verdict = first[1] if first else "ON-COURSE"
    return {"n": k, "cum": cum, "z_reg_last": zr, "z_zero_last": z0, "max_abs_z_reg": max(abs(s[2]) for s in steps),
            "first_exit_step": first[0] if first else None, "verdict": verdict,
            "zero_like": abs(z0) < band, "p_model_exit": exit_prob(k, band, sims, seed) if sims else None,
            "band": band, "mu": mu, "sigma": sigma}


def render(r):
    lines = [f"dead-reckoning-cone: {r['verdict']}" + ("  (INDISTINGUISHABLE-FROM-ZERO)" if r["zero_like"] else ""),
             f"  {r['n']} steps, cumulative {r['cum']:.6g} vs course {r['n'] * r['mu']:.6g} "
             f"(mu {r['mu']}, sigma {r['sigma']}, band {r['band']})",
             f"  last z vs course {r['z_reg_last']:+.2f}, vs zero edge {r['z_zero_last']:+.2f}, max |z| vs course "
             f"{r['max_abs_z_reg']:.2f}"]
    if r["first_exit_step"]:
        lines.append(f"  left the cone at step {r['first_exit_step']}")
    if r["p_model_exit"] is not None:
        lines.append(f"  a path from the registered model itself leaves the band within {r['n']} steps "
                     f"{100 * r['p_model_exit']:.0f}% of the time - read an exit against that")
    return "\n".join(lines)


def load(path, field=None):
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    if field is None:
        return [float(l) for l in lines]
    return [float(json.loads(l)[field]) for l in lines if json.loads(l).get(field) is not None]


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    steps, first = walk([0.01] * 50, 0.01, 0.02)
    check("path exactly on course -> z 0 at every step, no exit", first is None and all(abs(s[2]) < 1e-9 for s in steps))
    check("on-course path is far from zero (z_zero last = 50*.01/(.02*sqrt50))",
          abs(steps[-1][3] - 0.5 / (0.02 * math.sqrt(50))) < 1e-9)
    steps, first = walk([-0.01] * 10, 0.01, 0.02, band=2.0)
    # z_k = (-0.01k - 0.01k)/(0.02 sqrt k) = -sqrt(k); |z| > 2 first at k = 5
    check("losing path leaves BELOW at step 5 (z_k = -sqrt(k))", first == (5, "BELOW-COURSE"))
    check("winning path leaves ABOVE", walk([0.05] * 10, 0.01, 0.02)[1][1] == "ABOVE-COURSE")
    check("band is strict: |z| = 2 exactly stays on course", walk([-0.01] * 4, 0.01, 0.02)[1] is None)
    p10, p200 = exit_prob(10, 2.0, 800, 3), exit_prob(200, 2.0, 800, 3)
    check("watched every step, the model itself exits more often than 5% and more with n", 0.05 < p10 < p200)
    check("one look exits ~4.6% (P|Z|>2); 200 looks exit > 25%",
          abs(exit_prob(1, 2.0, 4000, 5) - 0.0455) < 0.012 and p200 > 0.25)
    check("on-course strong edge is not zero-like", report([0.01] * 50, 0.01, 0.02, sims=0)["zero_like"] is False)
    r = report([0.0] * 30, 0.01, 0.05, sims=0)
    check("flat record: zero-like and below course", r["zero_like"] and r["z_reg_last"] < 0)
    for bad in (lambda: walk([0.1], 0.0, 0.0), lambda: walk([], 0.0, 1.0), lambda: walk([float("nan")], 0, 1)):
        try:
            bad()
            check("bad input refused", False)
        except Refused:
            check("bad input refused", True)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("record", nargs="?", help="one return per line, or JSONL with --field")
    ap.add_argument("--field")
    ap.add_argument("--mu", type=float, help="registered expected return per step")
    ap.add_argument("--sigma", type=float, help="registered volatility per step")
    ap.add_argument("--band", type=float, default=2.0)
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.record or a.mu is None or a.sigma is None:
        ap.error("record, --mu and --sigma are required")
    try:
        r = report(load(a.record, a.field), a.mu, a.sigma, a.band, a.sims, a.seed)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0 if r["verdict"] == "ON-COURSE" else 1


if __name__ == "__main__":
    sys.exit(main())
