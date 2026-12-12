"""logistic_growth - growth that saturates at a carrying capacity, and where a series sits on the S-curve.

Fascination: logistic growth. Nothing grows exponentially forever - bacteria in a flask, a product's adoption,
a population all accelerate, then slow and level off at a carrying capacity K as resources run short. The curve
is an S: exponential early, steepest at K/2, flattening toward K. Mistaking the early part for pure exponential
is how forecasts blow up. This simulates the S-curve, estimates K from three points, and says which phase a
value is in. K is never below the data: when the three-point fit lands under the latest observation, there is no
rising S-curve through the points and fit() says "no logistic fit (growth re-accelerated)" with the raw growth
instead (survey 2026-10-24: (687, 695, 741) gave K=685 and read 'near capacity'). Pure stdlib.

    from logistic_growth import simulate, phase, estimate_capacity, fit
    python logistic_growth.py 687 695 741   # fit three equally-spaced observations
    python logistic_growth.py --selftest   # 7/7; the curve approaches K without overshoot; K recovered from 3 points
"""
from __future__ import annotations

import sys


def simulate(x0: float, r: float, K: float, steps: int) -> list:
    """Discrete logistic growth x <- x + r*x*(1 - x/K). Returns the trajectory (length steps+1)."""
    x = x0
    out = [x]
    for _ in range(steps):
        x = x + r * x * (1 - x / K)
        out.append(x)
    return out


def phase(current: float, K) -> dict:
    """Where on the S-curve a value sits, as a fraction of capacity. A value above K (or no K at all) is not 'near
    capacity': no logistic curve with that ceiling produced it, and the label says so."""
    if K is None or K <= 0 or current > K * (1 + 1e-9):
        frac = round(current / K, 4) if K and K > 0 else None
        return {"fraction": frac, "phase": "no logistic fit (value above capacity)"}
    frac = current / K
    label = ("near capacity" if frac >= 0.9 else "saturating" if frac > 0.5 else
             "accelerating" if frac > 0.1 else "early")
    return {"fraction": round(frac, 4), "phase": label}


def estimate_capacity(y1: float, y2: float, y3: float):
    """Estimate the carrying capacity K from three equally-spaced points of a logistic curve (closed form).
    None when the points admit no rising S-curve: a degenerate denominator (pure exponential, no ceiling) or a K
    below the data itself - the three-point formula then describes a curve the series is not on (survey 2026-10-24:
    (687, 695, 741) gave K=685 under the latest 741)."""
    den = y2 * y2 - y1 * y3
    if den == 0:
        return None
    K = y2 * (y1 * y2 + y2 * y3 - 2 * y1 * y3) / den
    return K if K >= max(y1, y2, y3) * (1 - 1e-9) else None


def fit(y1: float, y2: float, y3: float) -> dict:
    """Three equally-spaced observations -> {K, fraction, phase, growth, latest}. When no rising S-curve passes
    through them, K is None, the phase says why, and the raw growth (the two steps) stands in for the ceiling."""
    steps = [y2 - y1, y3 - y2]
    K = estimate_capacity(y1, y2, y3)
    if K is None:
        if y3 < y1:
            why = "series is falling, not growing"
        elif y2 * y2 - y1 * y3 == 0:
            why = "exponential, no ceiling in these points"
        else:
            why = "growth re-accelerated" if steps[1] > steps[0] else "points are not on a rising S-curve"
        return {"K": None, "fraction": None, "phase": f"no logistic fit ({why})", "growth": steps, "latest": y3}
    return {"K": K, **phase(y3, K), "growth": steps, "latest": y3}


def render(f: dict) -> str:
    growth = ", ".join(f"{s:+g}" for s in f["growth"])
    if f["K"] is None:
        return f"{f['phase']}: latest {f['latest']:g}, raw growth {growth} - no ceiling estimate"
    return f"K={f['K']:.1f} phase={f['phase']} fraction={f['fraction']} latest={f['latest']:g} growth {growth}"


def _selftest() -> bool:
    ok = {}
    traj = simulate(1.0, r=0.5, K=100.0, steps=200)
    ok["the curve approaches the carrying capacity"] = (abs(traj[-1] - 100) < 1.0)
    ok["it never overshoots the capacity"] = (max(traj) <= 100 + 1e-6)
    ok["growth is monotone from below"] = all(traj[i + 1] >= traj[i] - 1e-9 for i in range(len(traj) - 1))
    # phase labels
    ok["a value near K reads 'near capacity'"] = (phase(95, 100)["phase"] == "near capacity")
    ok["an early value reads 'early'"] = (phase(5, 100)["phase"] == "early")
    # recover K from three equally spaced points of the trajectory
    k_est = estimate_capacity(traj[10], traj[20], traj[30])
    ok["K is recovered from three points (~100)"] = (k_est is not None and abs(k_est - 100) < 10)
    # survey 2026-10-24: (687, 695, 741) gave K=685 below the latest 741 and still read 'near capacity'
    bad = fit(687, 695, 741)
    ok["re-accelerated points give no K below the data: 'no logistic fit', raw growth shown, never 'near capacity'"] = (
        estimate_capacity(687, 695, 741) is None and bad["K"] is None
        and bad["phase"] == "no logistic fit (growth re-accelerated)" and bad["growth"] == [8, 46]
        and phase(741, 685)["phase"] != "near capacity" and fit(655, 687, 695)["phase"] == "near capacity")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  final={traj[-1]:.2f}, K_est={k_est:.2f}; {render(bad)}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if len(argv) == 3:
        try:
            y = [float(a) for a in argv]
        except ValueError:
            print("usage: python logistic_growth.py y1 y2 y3   (three equally-spaced observations)")
            return 2
        print(render(fit(*y)))
        return 0
    print("logistic_growth: python logistic_growth.py y1 y2 y3, or "
          "from logistic_growth import simulate, phase, estimate_capacity, fit")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
