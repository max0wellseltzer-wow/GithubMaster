"""fermi - Drake-equation style estimates: a total as a sum of products of uncertain factors (backs fermi-estimate).

Frank Drake (1961) wrote the number of communicating civilisations as N = R* . fp . ne . fl . fi . fc . L, a
product of factors each known only to a range. The method generalises: write any "how many / how much" as a
product (or a sum of products) of factors, give each factor a low/high range read as a 90% interval, and
propagate. Because a product is a sum in log space, a product of log-normals is exactly log-normal, so the
analytic answer is: log total ~ Normal(sum mu_i, sum s_i^2), with mu_i = (ln lo + ln hi)/2 and
s_i = (ln hi - ln lo) / (2 * 1.6449)  [z_0.95 = 1.6449, from memory - verify]. Each factor's share of the
log-variance (s_i^2 / sum s^2) says which factor to research next. A seeded Monte Carlo handles sums of
products (and 'normal' factors) and cross-checks the analytic band.

    from fermi import estimate, report
    est = estimate({"users": (2e4, 2e5), "conv": (0.005, 0.03), "arpu": (5, 40)})
    print(report(est))
    estimate([{"a": (1, 3)}, {"b": (10, 20), "c": 0.5}])     # sum of two product terms
    python fermi.py --selftest
"""
from __future__ import annotations

import math
import random
import sys

Z90 = 1.6448536269514722   # two-sided 90% normal quantile (from memory - verify)


def _factor(name, spec):
    """Normalise a factor spec: number -> constant; (lo, hi) -> log-normal 90% interval; (lo, hi, 'normal')."""
    if isinstance(spec, (int, float)):
        lo = hi = float(spec)
        dist = "const"
    else:
        lo, hi = float(spec[0]), float(spec[1])
        dist = spec[2] if len(spec) > 2 else "lognormal"
        if lo == hi:
            dist = "const"
    if not (math.isfinite(lo) and math.isfinite(hi)):
        raise ValueError(f"factor {name!r}: non-finite range")
    if lo > hi:
        raise ValueError(f"factor {name!r}: low {lo} > high {hi}")
    if dist == "const":
        if lo <= 0:
            raise ValueError(f"factor {name!r}: constant must be > 0 (log space)")
        return {"name": name, "dist": "const", "lo": lo, "hi": hi, "mu": math.log(lo), "s": 0.0}
    if dist == "lognormal":
        if lo <= 0:
            raise ValueError(f"factor {name!r}: log-normal range needs low > 0 (got {lo}); use 'normal'")
        return {"name": name, "dist": dist, "lo": lo, "hi": hi,
                "mu": (math.log(lo) + math.log(hi)) / 2, "s": (math.log(hi) - math.log(lo)) / (2 * Z90)}
    if dist == "normal":
        return {"name": name, "dist": dist, "lo": lo, "hi": hi, "mu": (lo + hi) / 2, "s": (hi - lo) / (2 * Z90)}
    raise ValueError(f"factor {name!r}: unknown distribution {dist!r}")


def _quantile(sorted_xs, q):
    n = len(sorted_xs)
    pos = q * (n - 1)
    i = int(pos)
    j = min(i + 1, n - 1)
    return sorted_xs[i] + (sorted_xs[j] - sorted_xs[i]) * (pos - i)


def estimate(model, n: int = 20000, seed="fermi-estimate") -> dict:
    """model: dict of factors (one product) or a list of such dicts (sum of products).
    Returns median, p05, p95 by Monte Carlo; the analytic log-normal answer when it is one all-log-normal product;
    and each factor's share of the uncertainty."""
    terms = [model] if isinstance(model, dict) else list(model)
    if not terms or any(not t for t in terms):
        raise ValueError("model needs at least one term with at least one factor")
    fs = [[_factor(f"{ti}.{k}" if len(terms) > 1 else k, v) for k, v in t.items()] for ti, t in enumerate(terms)]
    flat = [f for t in fs for f in t]
    rng = random.Random(seed)
    totals, zs = [], {f["name"]: [] for f in flat}
    for _ in range(n):
        tot = 0.0
        for t in fs:
            prod = 1.0
            for f in t:
                z = rng.gauss(0.0, 1.0)
                zs[f["name"]].append(z)
                if f["dist"] == "lognormal":
                    prod *= math.exp(f["mu"] + f["s"] * z)
                elif f["dist"] == "normal":
                    prod *= f["mu"] + f["s"] * z
                else:
                    prod *= f["lo"]
            tot += prod
        totals.append(tot)
    srt = sorted(totals)
    out = {"n": n, "median": _quantile(srt, 0.5), "p05": _quantile(srt, 0.05), "p95": _quantile(srt, 0.95),
           "mean": sum(totals) / n, "share": {}, "analytic": None}
    # uncertainty share: squared correlation of each factor's driving normal with log(total) (or total if
    # it can go non-positive), normalised. For one log-normal product this equals s_i^2 / sum s^2 exactly.
    pos = all(t > 0 for t in totals)
    y = [math.log(t) for t in totals] if pos else totals
    my = sum(y) / n
    vy = sum((v - my) ** 2 for v in y) / n
    raw = {}
    for f in flat:
        z = zs[f["name"]]
        if f["dist"] == "const" or vy == 0:
            raw[f["name"]] = 0.0
            continue
        mz = sum(z) / n
        cov = sum((a - mz) * (b - my) for a, b in zip(z, y)) / n
        vz = sum((a - mz) ** 2 for a in z) / n
        raw[f["name"]] = cov * cov / (vz * vy)
    tot_raw = sum(raw.values()) or 1.0
    out["share"] = {k: v / tot_raw for k, v in sorted(raw.items(), key=lambda kv: -kv[1])}
    if len(fs) == 1 and all(f["dist"] in ("lognormal", "const") for f in flat):
        mu = sum(f["mu"] for f in flat)
        var = sum(f["s"] ** 2 for f in flat)
        sd = math.sqrt(var)
        out["analytic"] = {"median": math.exp(mu), "p05": math.exp(mu - Z90 * sd), "p95": math.exp(mu + Z90 * sd),
                           "mean": math.exp(mu + var / 2), "log_sd": sd,
                           "share": {f["name"]: (f["s"] ** 2 / var if var else 0.0) for f in flat}}
    out["top_factor"] = next(iter(out["share"])) if out["share"] else None
    return out


def report(est: dict) -> str:
    g = lambda v: f"{v:,.4g}"
    lines = [f"median {g(est['median'])}   90% band {g(est['p05'])} .. {g(est['p95'])}   mean {g(est['mean'])}"
             f"   (Monte Carlo, n={est['n']})"]
    if est["analytic"]:
        a = est["analytic"]
        lines.append(f"analytic log-normal: median {g(a['median'])}   band {g(a['p05'])} .. {g(a['p95'])}"
                     f"   x/{math.exp(Z90 * a['log_sd']):.2f} at 90%")
    lines.append("uncertainty share (log space) - research the top one first:")
    for k, v in est["share"].items():
        lines.append(f"  {k:<24} {v:6.1%}")
    return "\n".join(lines)


def _selftest() -> bool:
    ok = {}
    rng = random.Random("fermi-estimate/selftest")
    model = {"a": (2, 8), "b": (0.01, 0.1), "c": (100, 400), "k": 3}
    e = estimate(model, n=20000, seed=rng.random())
    a = e["analytic"]
    gm = math.sqrt(2 * 8) * math.sqrt(0.01 * 0.1) * math.sqrt(100 * 400) * 3
    ok["analytic median = product of geometric means of the ranges"] = abs(a["median"] - gm) < 1e-9 * gm
    ok["Monte Carlo median and 5/95 band agree with the analytic log-normal within 5%"] = all(
        abs(e[k] / a[k] - 1) < 0.05 for k in ("median", "p05", "p95"))
    ok["the widest log-range factor (b, 10x) carries the most uncertainty; shares sum to 1"] = (
        e["top_factor"] == "b" and abs(sum(e["share"].values()) - 1) < 1e-9)
    ok["MC variance shares match analytic s_i^2/sum s^2 within 0.03; a constant has share 0"] = (
        all(abs(e["share"][k] - a["share"][k]) < 0.03 for k in "abc") and e["share"]["k"] == 0.0)
    s = estimate([{"x": 5, "y": 2}, {"z": 7}], n=200)
    ok["a sum of constant products is exact (5*2 + 7 = 17, zero band)"] = s["p05"] == s["p95"] == 17
    d = estimate({"x": (1, 10)}, n=3000, seed="same")
    ok["the same seed gives the same answer"] = d["median"] == estimate({"x": (1, 10)}, n=3000, seed="same")["median"]
    bad = []
    for spec in ({"x": (0, 5)}, {"x": (5, 1)}, {"x": (1, float("nan"))}, {}):
        try:
            estimate(spec, n=10)
            bad.append(False)
        except ValueError:
            bad.append(True)
    ok["planted bad input (zero low on log-normal, low>high, NaN, empty) raises, not a silent answer"] = all(bad)
    # Drake-style headline (illustrative ranges, not data): N = R* fp ne fl fi fc L
    drake = estimate({"R*": (1, 3), "fp": (0.5, 1), "ne": (0.1, 1), "fl": (0.01, 1), "fi": (0.001, 1),
                      "fc": (0.01, 0.5), "L": (100, 1e6)}, n=20000)
    ok["Drake headline: L and fi dominate the band (top two shares)"] = set(list(drake["share"])[:2]) == {"L", "fi"}
    print(f"     Drake: median N {drake['median']:.3g}, 90% band {drake['p05']:.2g}..{drake['p95']:.2g}, "
          f"top factor {drake['top_factor']} {drake['share'][drake['top_factor']]:.0%}")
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
