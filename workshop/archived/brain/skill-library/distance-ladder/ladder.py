"""ladder - propagate uncertainty through a chain of estimates, rung by rung (backs distance-ladder).

Astronomers cannot measure far distances directly; they build the cosmic distance ladder. Parallax calibrates
Cepheid variables, Cepheids (Leavitt's period-luminosity law) calibrate type Ia supernovae, supernovae
calibrate the Hubble flow. Each rung inherits every error below it and adds its own, so the top rung's error
budget is a sum over the whole chain, and a rung with a steep response can blow up a small error below it.
The same holds for prices -> returns -> volatility -> position size, or any pipeline of estimates.

A chain is a dict of INPUTS name -> (value, sd) and an ordered list of RUNGS (name, fn(env), own_sd, rel).
fn reads earlier names from env. own_sd is that rung's own error (absolute, or relative when rel=True), added
to its output. Two propagations:

  * linear (first-order / delta method): var(F) = sum_k (dF/de_k)^2 sd_k^2 over every input and every rung's
    own error, with derivatives taken numerically (central differences) [from memory - verify];
  * seeded Monte Carlo: sample every error as Normal, push through the chain, read sd and the 5-95% band.

Reported: final value, linear sd vs MC sd (a gap > 20% flags nonlinearity, so trust the MC), each source's
share of the variance, and each rung's AMPLIFICATION = its local gain, the largest |d ln(out) / d ln(in)| over
the values it reads. A rung with amplification > 2 turns a 1% error below it into > 2% above it.

    from ladder import propagate, report
    res = propagate(inputs, rungs, final="size")
    python ladder.py --selftest
"""
from __future__ import annotations

import math
import random
import sys


def _run(inputs, rungs, shocks):
    env = {k: v[0] + shocks.get(k, 0.0) for k, v in inputs.items()}
    for name, fn, sd, rel in rungs:
        try:
            out = float(fn(env))
        except KeyError as e:
            raise ValueError(f"rung {name!r} reads {e.args[0]!r}, which is not an input or an earlier rung")
        e = shocks.get("@" + name, 0.0)
        env[name] = out * (1 + e) if rel else out + e
    return env


def _norm_rungs(rungs):
    out = []
    for r in rungs:
        name, fn = r[0], r[1]
        sd = float(r[2]) if len(r) > 2 else 0.0
        rel = bool(r[3]) if len(r) > 3 else False
        if sd < 0 or not math.isfinite(sd):
            raise ValueError(f"rung {name!r}: own sd must be finite and >= 0")
        out.append((name, fn, sd, rel))
    return out


def propagate(inputs: dict, rungs: list, final: str = None, n: int = 20000, seed="distance-ladder",
              amp_flag: float = 2.0) -> dict:
    if not rungs:
        raise ValueError("need at least one rung")
    for k, (v, sd) in inputs.items():
        if not (math.isfinite(v) and math.isfinite(sd)) or sd < 0:
            raise ValueError(f"input {k!r}: value and sd must be finite, sd >= 0")
    rungs = _norm_rungs(rungs)
    names = [r[0] for r in rungs]
    if len(set(names) | set(inputs)) != len(names) + len(inputs):
        raise ValueError("rung and input names must be unique")
    final = final or names[-1]
    base = _run(inputs, rungs, {})
    F = base[final]
    sources = {k: sd for k, (v, sd) in inputs.items() if sd > 0}
    sources.update({"@" + nm: sd for nm, fn, sd, rel in rungs if sd > 0})
    grad, contrib = {}, {}
    for s, sd in sources.items():
        h = sd * 1e-3
        g = (_run(inputs, rungs, {s: h})[final] - _run(inputs, rungs, {s: -h})[final]) / (2 * h)
        grad[s] = g
        contrib[s] = (g * sd) ** 2
    var_lin = sum(contrib.values())
    sd_lin = math.sqrt(var_lin)
    # amplification: each rung's local gain = largest |d ln out / d ln upstream| over the values it reads directly
    amp, h = {}, 1e-6
    for k, (nm, fn, sd, rel) in enumerate(rungs):
        out = base[nm]
        best = 0.0
        for d in list(inputs) + names[:k]:
            v = base[d]
            if v == 0 or out == 0:
                continue
            env = {kk: vv for kk, vv in base.items()}
            env[d] = v * (1 + h)
            up = float(fn(env))
            env[d] = v * (1 - h)
            dn = float(fn(env))
            best = max(best, abs((up - dn) / (2 * h) / out))
        amp[nm] = best
    rng = random.Random(seed)
    keys = list(sources)
    ys = []
    for _ in range(n):
        try:
            y = _run(inputs, rungs, {k: rng.gauss(0.0, sources[k]) for k in keys})[final]
        except (ZeroDivisionError, ValueError, OverflowError):
            y = float("nan")
        ys.append(y)
    good = sorted(y for y in ys if math.isfinite(y))
    bad = n - len(good)
    m = sum(good) / len(good)
    sd_mc = math.sqrt(sum((y - m) ** 2 for y in good) / (len(good) - 1))
    q = lambda p: good[int(p * (len(good) - 1))]
    share = {k.lstrip("@") + (" (own error)" if k.startswith("@") else " (input)"): v / var_lin if var_lin else 0.0
             for k, v in sorted(contrib.items(), key=lambda kv: -kv[1])}
    return {"final": final, "value": F, "sd_linear": sd_lin, "sd_mc": sd_mc, "mc_mean": m, "p05": q(0.05),
            "p50": q(0.5), "p95": q(0.95), "mc_failed": bad, "share": share,
            "top_source": next(iter(share)) if share else None, "amplification": amp,
            "amplified": [k for k, v in amp.items() if v > amp_flag],
            "nonlinear": (abs(sd_mc / sd_lin - 1) > 0.2) if sd_lin else False, "trail": base}


def report(r: dict) -> str:
    g = lambda v: f"{v:.4g}"
    lines = [f"{r['final']} = {g(r['value'])}   linear sd {g(r['sd_linear'])}   MC sd {g(r['sd_mc'])}"
             f"   MC 90% band {g(r['p05'])} .. {g(r['p95'])}"
             + ("   NONLINEAR - trust the Monte Carlo" if r["nonlinear"] else "")
             + (f"   ({r['mc_failed']} MC draws failed)" if r["mc_failed"] else "")]
    lines.append("error budget (share of variance):")
    lines += [f"  {k:<32} {v:6.1%}" for k, v in r["share"].items()]
    lines.append("amplification (each rung's local gain, |d ln out / d ln in|):")
    lines += [f"  {k:<32} {v:6.2f}{'   AMPLIFIED' if k in r['amplified'] else ''}" for k, v in r["amplification"].items()]
    return "\n".join(lines)


def _selftest() -> bool:
    ok = {}
    rng = random.Random("distance-ladder/selftest")
    seed = rng.random()
    r = propagate({"a": (3.0, 0.3), "b": (5.0, 0.4)}, [("s", lambda e: e["a"] + e["b"])], seed=seed)
    ok["sum rung: linear sd = sqrt(0.3^2 + 0.4^2) = 0.5 exactly; MC within 3%"] = (
        abs(r["sd_linear"] - 0.5) < 1e-6 and abs(r["sd_mc"] / 0.5 - 1) < 0.03)
    r = propagate({"a": (10.0, 0.2), "b": (4.0, 0.12)}, [("p", lambda e: e["a"] * e["b"], 0.05, True)], seed=seed)
    exp_rel = math.sqrt(0.02 ** 2 + 0.03 ** 2 + 0.05 ** 2)
    ok["product rung: relative errors add in quadrature (2%, 3%, own 5%); own error is the top source"] = (
        abs(r["sd_linear"] / r["value"] - exp_rel) < 1e-4 and r["top_source"] == "p (own error)"
        and abs(sum(r["share"].values()) - 1) < 1e-9)
    # prices -> volatility -> annualised vol -> position size (illustrative numbers)
    inputs = {"daily_vol": (0.02, 0.02 / math.sqrt(2 * 60)), "equity": (100000.0, 0.0)}
    rungs = [("ann_vol", lambda e: e["daily_vol"] * math.sqrt(252), 0.10, True),
             ("weight", lambda e: 0.10 / e["ann_vol"]),
             ("dollars", lambda e: e["weight"] * e["equity"])]
    r = propagate(inputs, rungs, seed=seed)
    ok["vol-target ladder: ann_vol model error dominates and no rung is amplified (elasticity 1)"] = (
        r["top_source"] == "ann_vol (own error)" and not r["amplified"]
        and abs(r["amplification"]["ann_vol"] - 1) < 1e-3)
    print(f"     vol-target ladder: dollars {r['value']:.0f} +- {r['sd_linear']:.0f} (linear) / {r['sd_mc']:.0f} (MC),"
          f" top source {r['top_source']} {r['share'][r['top_source']]:.0%}")
    r = propagate({"x": (1.0, 0.005)}, [("gap", lambda e: e["x"] - 0.9), ("lev", lambda e: 1 / e["gap"])], seed=seed)
    ok["a rung next to a pole (gap = x - 0.9 at x=1, gain 10) is the only one flagged AMPLIFIED"] = (
        r["amplified"] == ["gap"] and abs(r["amplification"]["gap"] - 10) < 1e-3
        and abs(r["amplification"]["lev"] - 1) < 1e-3 and abs(r["sd_linear"] / r["value"] - 0.05) < 1e-3)
    r = propagate({"x": (0.0, 1.5)}, [("y", lambda e: math.exp(e["x"]))], seed=seed)
    ok["a strongly nonlinear rung (exp of a wide input) is flagged NONLINEAR (MC sd >> linear sd)"] = (
        r["nonlinear"] and r["sd_mc"] > 2 * r["sd_linear"])
    a = propagate({"a": (1.0, 0.1)}, [("y", lambda e: e["a"] ** 2)], n=2000, seed="s")
    ok["the same seed gives the same Monte Carlo"] = a["sd_mc"] == propagate(
        {"a": (1.0, 0.1)}, [("y", lambda e: e["a"] ** 2)], n=2000, seed="s")["sd_mc"]
    bad = []
    for inp, rg in (({"a": (1.0, 0.1)}, [("y", lambda e: e["nope"])]), ({"a": (1.0, -0.1)}, [("y", lambda e: e["a"])]),
                    ({"a": (1.0, 0.1)}, [("y", lambda e: e["a"], -1.0)]), ({"a": (1.0, 0.1)}, [])):
        try:
            propagate(inp, rg, n=10)
            bad.append(False)
        except ValueError:
            bad.append(True)
    ok["planted bad input (unknown name, negative sd, negative own sd, no rungs) raises"] = all(bad)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
