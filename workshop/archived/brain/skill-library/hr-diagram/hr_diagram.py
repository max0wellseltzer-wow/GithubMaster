"""hr_diagram - a Hertzsprung-Russell diagram for anything: robust main sequence + giants/dwarfs (backs hr-diagram).

Hertzsprung (1911) and Russell (1913) plotted stars by luminosity against colour/temperature and found most
lie on one band, the main sequence, with giants far above it and white dwarfs far below. The band is the
"normal" relation between two properties; the off-band stars are the interesting ones. Here: fit the band
with a Theil-Sen line (slope = median of all pairwise slopes, intercept = median of y - b*x; robust to ~29%
outliers, from memory - verify), compute residuals, convert them to robust z = (r - median r) / (1.4826 * MAD)
[1.4826 makes MAD consistent with a normal sd, from memory - verify], and classify GIANT (z > k), DWARF
(z < -k), else MAIN SEQUENCE. Optional log axes, as astronomers plot luminosity.

    from hr_diagram import classify, report
    res = classify(names, xs, ys, k=3.0, logx=False, logy=False)
    print(report(res))
    python hr_diagram.py --selftest
"""
from __future__ import annotations

import math
import random
import sys

MAD_K = 1.4826   # from memory - verify


def _median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def theil_sen(xs, ys, max_pairs: int = 200000, seed="hr-diagram"):
    """Median pairwise slope (pairs with equal x skipped) and median intercept. Subsamples pairs when n is large."""
    n = len(xs)
    total = n * (n - 1) // 2
    slopes = []
    if total <= max_pairs:
        for i in range(n):
            for j in range(i + 1, n):
                if xs[j] != xs[i]:
                    slopes.append((ys[j] - ys[i]) / (xs[j] - xs[i]))
    else:
        rng = random.Random(seed)
        for _ in range(max_pairs):
            i, j = rng.randrange(n), rng.randrange(n)
            if xs[j] != xs[i]:
                slopes.append((ys[j] - ys[i]) / (xs[j] - xs[i]))
    if not slopes:
        raise ValueError("all x values are equal - no slope to fit")
    b = _median(slopes)
    a = _median([y - b * x for x, y in zip(xs, ys)])
    return a, b


def classify(names, xs, ys, k: float = 3.0, logx: bool = False, logy: bool = False) -> dict:
    if not (len(names) == len(xs) == len(ys)):
        raise ValueError("names, xs and ys must be the same length")
    if len(xs) < 3:
        raise ValueError("need at least 3 items to fit a main sequence")
    X, Y = [], []
    for nm, x, y in zip(names, xs, ys):
        x, y = float(x), float(y)
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"item {nm!r}: non-finite value")
        if (logx and x <= 0) or (logy and y <= 0):
            raise ValueError(f"item {nm!r}: log axis needs a positive value")
        X.append(math.log10(x) if logx else x)
        Y.append(math.log10(y) if logy else y)
    a, b = theil_sen(X, Y)
    r = [y - (a + b * x) for x, y in zip(X, Y)]
    mr = _median(r)
    mad = _median([abs(v - mr) for v in r])
    scale = MAD_K * mad
    if scale == 0:   # more than half the points sit exactly on the line: fall back to mean abs deviation
        scale = sum(abs(v - mr) for v in r) / len(r) or 1.0
    items = []
    for nm, x, y, res in zip(names, xs, ys, r):
        z = (res - mr) / scale
        cls = "GIANT" if z > k else ("DWARF" if z < -k else "MAIN SEQUENCE")
        items.append({"name": nm, "x": x, "y": y, "resid": res, "z": z, "class": cls})
    out = {"intercept": a, "slope": b, "k": k, "scale": scale, "logx": logx, "logy": logy, "items": items}
    out["giants"] = sorted((i for i in items if i["class"] == "GIANT"), key=lambda i: -i["z"])
    out["dwarfs"] = sorted((i for i in items if i["class"] == "DWARF"), key=lambda i: i["z"])
    return out


def report(res: dict, xlabel="x", ylabel="y") -> str:
    lx = f"log10({xlabel})" if res["logx"] else xlabel
    ly = f"log10({ylabel})" if res["logy"] else ylabel
    n = len(res["items"])
    lines = [f"main sequence: {ly} = {res['intercept']:.4g} + {res['slope']:.4g} * {lx}   (Theil-Sen, n={n})",
             f"MAIN {n - len(res['giants']) - len(res['dwarfs'])}   GIANT {len(res['giants'])}"
             f"   DWARF {len(res['dwarfs'])}   (|robust z| > {res['k']})"]
    for lab, grp in (("GIANT (far above the band)", res["giants"]), ("DWARF (far below the band)", res["dwarfs"])):
        if grp:
            lines.append(lab + ":")
            lines += [f"  {i['name']:<24} x={i['x']:<10.4g} y={i['y']:<10.4g} z={i['z']:+.1f}" for i in grp]
    return "\n".join(lines)


def _ols(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def _selftest() -> bool:
    ok = {}
    rng = random.Random("hr-diagram/selftest")
    xs = [rng.uniform(0, 10) for _ in range(120)]
    ys = [1 + 2 * x + rng.gauss(0, 0.3) for x in xs]
    names = [f"s{i}" for i in range(120)]
    for i in (5, 17, 60):
        ys[i] += 5.0           # planted giants
    for i in (33, 90):
        ys[i] -= 5.0           # planted dwarfs
    res = classify(names, xs, ys)
    ok["Theil-Sen recovers the main sequence (slope 2 +- 0.05, intercept 1 +- 0.2)"] = (
        abs(res["slope"] - 2) < 0.05 and abs(res["intercept"] - 1) < 0.2)
    ok["the three planted giants and two planted dwarfs are exactly the flagged items"] = (
        {g["name"] for g in res["giants"]} == {"s5", "s17", "s60"} and {d["name"] for d in res["dwarfs"]} == {"s33", "s90"})
    # 25% contamination all on one side: OLS is dragged, Theil-Sen is not
    ys2 = [1 + 2 * x + rng.gauss(0, 0.3) + (15 if i % 4 == 0 and x > 5 else 0) for i, x in enumerate(xs)]
    r2 = classify(names, xs, ys2)
    ols_b = _ols(xs, ys2)[1]
    ok["with one-sided contamination Theil-Sen stays near 2 while OLS is dragged off"] = (
        abs(r2["slope"] - 2) < 0.15 and abs(ols_b - 2) > 0.5)
    lx = [10 ** rng.uniform(0, 4) for _ in range(80)]
    ly = [3 * v ** 0.5 * math.exp(rng.gauss(0, 0.05)) for v in lx]
    r3 = classify([str(i) for i in range(80)], lx, ly, logx=True, logy=True)
    ok["log-log axes recover a power law (exponent 0.5) with no false flags"] = (
        abs(r3["slope"] - 0.5) < 0.03 and not r3["giants"] and not r3["dwarfs"])
    flat = classify(list("abcdef"), [1, 2, 3, 4, 5, 6], [2, 4, 6, 8, 10, 30])
    ok["points exactly on a line (MAD = 0) still classify: only the off-line one is a GIANT"] = (
        [g["name"] for g in flat["giants"]] == ["f"] and not flat["dwarfs"])
    bad = []
    for args, kw in (((["a", "b"], [1, 2], [1, 2]), {}), ((["a", "b", "c"], [1, 2], [1, 2, 3]), {}),
                     ((["a", "b", "c"], [1, float("inf"), 3], [1, 2, 3]), {}),
                     ((["a", "b", "c"], [1, 0, 3], [1, 2, 3]), {"logx": True}),
                     ((["a", "b", "c"], [2, 2, 2], [1, 2, 3]), {})):
        try:
            classify(*args, **kw)
            bad.append(False)
        except ValueError:
            bad.append(True)
    ok["planted bad input (too few, ragged, inf, log of 0, all-equal x) raises"] = all(bad)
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
