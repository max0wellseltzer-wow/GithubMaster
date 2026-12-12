"""escape_velocity - the smallest push that flips a rule's decision, in units of each input's own volatility
(backs the escape-velocity skill).

Astronomy: escape velocity v_esc = sqrt(2 G M / r) is the minimum speed that takes a body from bound to unbound
(from memory - verify). It is a MARGIN: how much kick separates "stays" from "leaves". For a trading or
engineering rule the same question is: how much would the inputs have had to move for this decision to come out
the other way? Measured in standard deviations of each input's recent moves, it says how close the signal came
to not firing.

Method: inputs are rescaled z_i = (x_i - x0_i) / scale_i. Per input, a geometric outward scan brackets the first
flip in each direction and bisection pins it. Jointly, the minimum-norm (L2, in sd units) flip is searched along
all +-axis and +-pair directions plus seeded random directions (radius by scan + bisection), then refined by a
coordinate search on the direction. For a linear rule w.x > c this converges to the analytic distance
|w.x0 - c| / ||w * scale|| (checked in the selftest). The decision boundary is assumed to be crossed the first
time along a ray; a rule with holes inside the scan step can be missed (stated in the result as `max_sd`).

    from escape_velocity import escape, threshold_rule, scales_from_history
    rule = lambda v: v["rsi"] < 30 and v["vol_ratio"] > 2
    r = escape(rule, {"rsi": 27.5, "vol_ratio": 2.4}, {"rsi": 4.0, "vol_ratio": 0.3})
    r["joint"]["sd"], r["per_input"]["rsi"], r["verdict"]
    python escape_velocity.py --selftest
"""
from __future__ import annotations

import math
import random
import sys


def threshold_rule(name, threshold, above=True):
    """Rule that fires when inputs[name] is above (or below) a threshold."""
    return (lambda v: v[name] > threshold) if above else (lambda v: v[name] < threshold)


def scales_from_history(history, window=20, diffs=True):
    """Per-input scale = sample sd of the last `window` first differences (typical one-step move), or of levels."""
    out = {}
    for k, xs in history.items():
        xs = [float(x) for x in xs][-(window + 1 if diffs else window):]
        v = [b - a for a, b in zip(xs, xs[1:])] if diffs else xs
        if len(v) < 2:
            raise ValueError(f"history for {k} too short")
        m = sum(v) / len(v)
        out[k] = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    return out


class _Problem:
    def __init__(self, rule, inputs, scales, max_sd):
        self.rule, self.names = rule, list(inputs)
        if not self.names:
            raise ValueError("no inputs")
        for k in self.names:
            if k not in scales:
                raise ValueError(f"no scale for input {k}")
            s = float(scales[k])
            if not (math.isfinite(s) and s > 0):
                raise ValueError(f"scale for {k} must be a positive finite number (got {scales[k]!r})")
            if not math.isfinite(float(inputs[k])):
                raise ValueError(f"input {k} is not finite")
        self.x0 = {k: float(inputs[k]) for k in self.names}
        self.sc = {k: float(scales[k]) for k in self.names}
        self.d0 = bool(rule(dict(self.x0)))
        self.max_sd = float(max_sd)
        self.evals = 0

    def flips(self, z):
        self.evals += 1
        v = {k: self.x0[k] + zi * self.sc[k] for k, zi in zip(self.names, z)}
        return bool(self.rule(v)) != self.d0

    def radius(self, u, r_min=1e-3, grow=1.15, bis=40):
        """Smallest r with flips(r*u) found by outward scan then bisection; None if no flip up to max_sd."""
        lo, r = 0.0, r_min
        while r <= self.max_sd * (1 + 1e-12):
            if self.flips([r * ui for ui in u]):
                hi = r
                for _ in range(bis):
                    mid = 0.5 * (lo + hi)
                    if self.flips([mid * ui for ui in u]):
                        hi = mid
                    else:
                        lo = mid
                return hi
            lo, r = r, r * grow
        return None


def _unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n > 0 else None


def escape(rule, inputs, scales, max_sd=10.0, n_random=16, refine_iters=60, seed="escape_velocity"):
    """Per-input and joint minimal flips, in sd units. Verdict on the joint margin:
    FRAGILE (< 0.5 sd), MARGINAL (< 1 sd), SOLID (>= 1 sd), UNREACHABLE (no flip within max_sd)."""
    P = _Problem(rule, inputs, scales, max_sd)
    n = len(P.names)
    per = {}
    for i, k in enumerate(P.names):
        best = None
        for sgn in (1.0, -1.0):
            u = [0.0] * n
            u[i] = sgn
            r = P.radius(u)
            if r is not None and (best is None or r < abs(best)):
                best = sgn * r
        per[k] = None if best is None else {"sd": best, "raw": best * P.sc[k], "flip_at": P.x0[k] + best * P.sc[k]}
    dirs = []
    for i in range(n):
        for s in (1.0, -1.0):
            u = [0.0] * n
            u[i] = s
            dirs.append(u)
    if n <= 12:
        for i in range(n):
            for j in range(i + 1, n):
                for si in (1.0, -1.0):
                    for sj in (1.0, -1.0):
                        u = [0.0] * n
                        u[i], u[j] = si, sj
                        dirs.append(_unit(u))
    rng = random.Random(seed)
    for _ in range(n_random):
        u = _unit([rng.gauss(0, 1) for _ in range(n)])
        if u:
            dirs.append(u)
    best_r, best_u = None, None
    for u in dirs:
        r = P.radius(u)
        if r is not None and (best_r is None or r < best_r):
            best_r, best_u = r, u
    if best_r is not None and n > 1:
        step = 0.25
        for _ in range(refine_iters):
            improved = False
            for i in range(n):
                for s in (step, -step):
                    cand = best_u[:]
                    cand[i] += s
                    cand = _unit(cand)
                    if cand is None:
                        continue
                    r = P.radius(cand, r_min=max(1e-3, 0.5 * best_r), grow=1.02)
                    if r is not None and r < best_r - 1e-12:
                        best_r, best_u, improved = r, cand, True
            if not improved:
                step *= 0.5
                if step < 1e-4:
                    break
    joint = None
    if best_r is not None:
        joint = {"sd": best_r, "move_sd": dict(zip(P.names, [best_r * u for u in best_u])),
                 "move_raw": {k: best_r * u * P.sc[k] for k, u in zip(P.names, best_u)}}
    m = None if joint is None else joint["sd"]
    verdict = ("UNREACHABLE" if m is None else "FRAGILE" if m < 0.5 else "MARGINAL" if m < 1.0 else "SOLID")
    return {"decision": P.d0, "per_input": per, "joint": joint, "verdict": verdict, "max_sd": max_sd,
            "evals": P.evals}


def _selftest() -> bool:
    ok = {}
    r = escape(threshold_rule("x", 1.0), {"x": 1.3}, {"x": 0.1})
    ok["threshold x>1 at x=1.3, sd 0.1: flips 3.0 sd down"] = abs(r["per_input"]["x"]["sd"] + 3.0) < 1e-6
    w, c = {"a": 1.0, "b": 2.0, "c": -1.0}, 1.0
    x0, sc = {"a": 0.9, "b": 0.6, "c": 0.4}, {"a": 0.2, "b": 0.1, "c": 0.5}
    lin = escape(lambda v: sum(w[k] * v[k] for k in w) > c, x0, sc)
    exact = abs(sum(w[k] * x0[k] for k in w) - c) / math.sqrt(sum((w[k] * sc[k]) ** 2 for k in w))
    ok["linear rule: joint margin matches analytic |w.x0-c|/||w*s|| within 1%"] = (
        abs(lin["joint"]["sd"] / exact - 1) < 0.01)
    singles = [abs(p["sd"]) for p in lin["per_input"].values() if p]
    ok["joint margin never exceeds the best single-input margin"] = lin["joint"]["sd"] <= min(singles) + 1e-9
    rule = lambda v: v["rsi"] < 30 and v["vol_ratio"] > 2
    ra = escape(rule, {"rsi": 27.5, "vol_ratio": 2.4}, {"rsi": 4.0, "vol_ratio": 0.3})
    ok["AND rule: rsi flips at +0.625 sd, vol at -1.333 sd, joint = the easier one"] = (
        abs(ra["per_input"]["rsi"]["sd"] - 0.625) < 1e-6 and abs(ra["per_input"]["vol_ratio"]["sd"] + 4 / 3) < 1e-6
        and abs(ra["joint"]["sd"] - 0.625) < 1e-3 and ra["verdict"] == "MARGINAL")
    rn = escape(threshold_rule("x", 1.0), {"x": 0.95}, {"x": 0.1})
    ok["a rule that did NOT fire reports its distance to firing (+0.5 sd)"] = (
        rn["decision"] is False and abs(rn["per_input"]["x"]["sd"] - 0.5) < 1e-6)
    ru = escape(lambda v: v["x"] > 0 or v["y"] > -1e9, {"x": 1.0, "y": 0.0}, {"x": 1.0, "y": 1.0})
    ok["an unflippable rule within max_sd is UNREACHABLE (None, not a fake number)"] = (
        ru["joint"] is None and ru["verdict"] == "UNREACHABLE")
    h = scales_from_history({"p": [0, 1, 3, 6, 10]}, window=4)
    ok["scales_from_history = sd of recent one-step moves"] = abs(h["p"] - math.sqrt(5 / 3)) < 1e-12
    try:
        escape(threshold_rule("x", 1.0), {"x": 1.3}, {"x": 0.0})
        ok["planted bad input (zero volatility scale) is rejected"] = False
    except ValueError:
        ok["planted bad input (zero volatility scale) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
