"""allometry - fit a power-law scaling Y = a*X^b and read the exponent (backs the allometry skill).

Fascination: allometry. An animal's metabolic rate scales as mass^0.75, its bone strength as mass^0.67 - not
linearly, by a power law, and the EXPONENT is the whole story. Costs, times, and resources scale the same way:
if doubling the input quadruples the time, the exponent is 2 (super-linear, a scaling problem); if it only
grows 1.7x, the exponent is 0.75 (sub-linear, economies of scale). This fits the power law in log-log space,
returns the exponent, coefficient, and fit quality, and labels the regime. Pure stdlib.

    from allometry import fit_power_law
    python allometry.py --selftest   # 6/6; recovers exponents 0.75, 2.0, 1.0; low r2 on a non-power relation
"""
from __future__ import annotations

import math
import sys


def fit_power_law(xs, ys) -> dict:
    """Fit Y = a*X^b by OLS on (log X, log Y). Returns the exponent b, coefficient a, r2 (fit quality in
    log-log), and the regime (sub-linear b<~1, linear, super-linear b>~1). Needs positive x and y."""
    pts = [(math.log(x), math.log(y)) for x, y in zip(xs, ys) if x > 0 and y > 0]
    n = len(pts)
    if n < 2:
        return {"exponent": None, "r2": None, "n": n}
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    b = sxy / sxx if sxx else 0.0
    loga = my - b * mx
    ss_tot = sum((p[1] - my) ** 2 for p in pts)
    ss_res = sum((p[1] - (loga + b * p[0])) ** 2 for p in pts)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 1.0
    regime = "sub-linear" if b < 0.95 else "super-linear" if b > 1.05 else "linear"
    return {"exponent": round(b, 4), "coefficient": round(math.exp(loga), 4),
            "r2": round(r2, 4), "regime": regime, "n": n}


def _selftest() -> bool:
    ok = {}
    xs = list(range(1, 101))
    r1 = fit_power_law(xs, [2 * x ** 0.75 for x in xs])
    ok["recovers a sub-linear exponent (0.75)"] = (abs(r1["exponent"] - 0.75) < 1e-6 and r1["regime"] == "sub-linear")
    ok["recovers the coefficient (~2)"] = (abs(r1["coefficient"] - 2) < 1e-3)
    r2 = fit_power_law(xs, [3 * x ** 2 for x in xs])
    ok["recovers a super-linear exponent (2.0)"] = (abs(r2["exponent"] - 2.0) < 1e-6 and r2["regime"] == "super-linear")
    ok["a clean power law fits near-perfectly (r2 ~ 1)"] = (r1["r2"] > 0.999)
    r3 = fit_power_law(xs, [5 * x for x in xs])
    ok["a linear relation gives exponent ~1"] = (abs(r3["exponent"] - 1.0) < 1e-6 and r3["regime"] == "linear")
    # an offset line y = x + 50 is NOT a power law -> poorer log-log fit than the clean power law
    r4 = fit_power_law(xs, [x + 50 for x in xs])
    ok["a non-power relation fits worse than a true power law"] = (r4["r2"] < r1["r2"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  fits: 0.75->{r1['exponent']}, 2.0->{r2['exponent']}, linear->{r3['exponent']}; offset-line r2={r4['r2']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("allometry is a library: from allometry import fit_power_law")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
