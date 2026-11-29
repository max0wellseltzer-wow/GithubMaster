"""pass_anatomy - give each real PASS the same ablations as matched null passes; flag the ones that look like luck.

A pass = a list of per-trade returns (time order) whose mean is significantly positive (one-sided t at alpha).
Ablation axes, each a one-sided p turned into depth z = -log10(p):
  base   the pass itself
  drop   drop the best max(1, 5%) trades            (OUTLIER-shaped passes collapse)
  half   the weaker of the two time halves          (one lucky stretch collapses)
  trim   10% trimmed mean (both tails)              (fat-tail passes collapse)
Null passes are built per real pass: resample its DEMEANED trades (same n, same shape, no edge), keep the
resamples that also pass at alpha, and give them the same ablations. The anatomy share of a real pass =
the fraction of its null passes that are at least as deep on EVERY axis. NULL-LIKE when share >= --share
(default 0.05): luck produces passes built like this one. DISTINCT otherwise. NOT-A-PASS if base p >= alpha.

Labels alone cannot do this: in experiments/false_pass_namer.py (2026-10-07) 129/141 real-edge passes and 17/18
clean-null passes were both labelled LUCK. Depth on every axis separates them.

    python pass_anatomy.py passes.csv --pass-col strategy --ret-col ret [--alpha 0.05] [--nulls 200]
    python pass_anatomy.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from collections import OrderedDict

AXES = ("base", "drop", "half", "trim")


def _betai(a, b, x):
    tiny = 1e-300
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0

    def cf(a, b, x):
        qab, qap, qam = a + b, a + 1.0, a - 1.0
        c, d = 1.0, 1.0 - qab * x / qap
        d = 1.0 / (d if abs(d) > tiny else tiny)
        h = d
        for m in range(1, 300):
            m2 = 2 * m
            for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
                d = 1.0 + aa * d
                d = 1.0 / (d if abs(d) > tiny else tiny)
                c = 1.0 + aa / c
                c = c if abs(c) > tiny else tiny
                h *= d * c
            if abs(d * c - 1.0) < 3e-14:
                break
        return h

    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * cf(a, b, x) / a
    return 1.0 - math.exp(lbt) * cf(b, a, 1.0 - x) / b


def p_greater(xs: list) -> float:
    """One-sided t-test p for mean > 0."""
    n = len(xs)
    if n < 3:
        return 1.0
    m = sum(xs) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in xs) / (n - 1))
    if sd == 0:
        return 0.0 if m > 0 else 1.0
    t = m / (sd / math.sqrt(n))
    two = _betai((n - 1) / 2.0, 0.5, (n - 1) / (n - 1 + t * t))
    return two / 2 if t > 0 else 1 - two / 2


def ablate(xs: list) -> dict:
    n = len(xs)
    k = max(1, math.ceil(0.05 * n))
    srt = sorted(xs)
    g = max(1, int(0.10 * n))
    trimmed = srt[g:n - g] if n - 2 * g >= 3 else srt
    half = n // 2
    ps = {"base": p_greater(xs), "drop": p_greater(srt[:n - k]),
          "half": max(p_greater(xs[:half]), p_greater(xs[half:])), "trim": p_greater(trimmed)}
    return {a: -math.log10(max(p, 1e-300)) for a, p in ps.items()} | {"p_" + a: p for a, p in ps.items()}


def dominates(null_ab: dict, real_ab: dict) -> bool:
    """A null pass dominates a real pass when it is at least as deep on EVERY ablation axis."""
    return all(null_ab[a] >= real_ab[a] for a in AXES)


def anatomy(xs: list, alpha: float = 0.05, nulls: int = 200, share: float = 0.05, seed: int = 1,
            max_draws: int = 40000) -> dict:
    real = ablate(xs)
    if real["p_base"] >= alpha:
        return {"verdict": "NOT-A-PASS", "real": real, "share": None, "null_passes": 0}
    rng = random.Random(seed)
    m = sum(xs) / len(xs)
    dm = [v - m for v in xs]
    got, draws, dominated = 0, 0, 0
    while got < nulls and draws < max_draws:
        draws += 1
        sim = [rng.choice(dm) for _ in dm]
        if p_greater(sim) >= alpha:
            continue
        got += 1
        ab = ablate(sim)
        dominated += dominates(ab, real)
    if got == 0:
        return {"verdict": "NO-NULL-PASSES", "real": real, "share": 0.0, "null_passes": 0, "draws": draws}
    sh = dominated / got
    return {"verdict": "NULL-LIKE" if sh >= share else "DISTINCT", "real": real, "share": sh,
            "null_passes": got, "draws": draws}


def render(results: dict) -> str:
    out = [f"{'pass':<18} {'p base':>8} {'p drop':>8} {'p half':>8} {'p trim':>8} {'nulls':>6} {'share':>6}  verdict"]
    for name, r in results.items():
        R = r["real"]
        sh = "-" if r["share"] is None else f"{r['share']:.3f}"
        out.append(f"{name:<18} {R['p_base']:>8.4f} {R['p_drop']:>8.4f} {R['p_half']:>8.4f} {R['p_trim']:>8.4f}"
                   f" {r['null_passes']:>6} {sh:>6}  {r['verdict']}")
    return "\n".join(out)


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    ck(abs(p_greater([1.0, 2.0, 3.0, -0.5, 0.7, 1.1, 0.2, -0.3, 0.9, 1.4]) - 0.00916) < 2e-4,
       "one-sided t p matches the t table (t = 2.875, df 9 -> 0.0092)")
    rng = random.Random(5)
    strong = [rng.gauss(0.6, 1.0) for _ in range(60)]
    r = anatomy(strong, nulls=150)
    ck(r["verdict"] == "DISTINCT" and r["share"] < 0.05, f"strong real edge (0.6 sd, n 60) -> {r['verdict']} share {r['share']}")
    rng = random.Random(6)
    noise = [rng.gauss(0, 1.0) for _ in range(38)]
    mu = sum(noise) / 38
    noise = [v - mu + 0.15 for v in noise]                # weak drift that does not pass alone
    monster = noise[:19] + [5.0] + noise[19:] + [5.0]       # two big trades carry the pass
    r = anatomy(monster, nulls=150)
    ck(r["real"]["p_base"] < 0.05 and r["real"]["p_drop"] > 0.15, "two-big-trade pass: base passes, drop-best collapses")
    ck(r["verdict"] == "NULL-LIKE", f"two-big-trade pass -> {r['verdict']} (share {r['share']:.3f})")
    # a threshold-luck pass: a no-edge series that happened to pass
    rng = random.Random(11)
    while True:
        luck = [rng.gauss(0, 1.0) for _ in range(40)]
        if 0.02 < p_greater(luck) < 0.05:
            break
    r = anatomy(luck, nulls=150)
    ck(r["verdict"] == "NULL-LIKE", f"a no-edge series that passed at p {r['real']['p_base']:.3f} -> {r['verdict']}")
    r = anatomy([rng.gauss(0, 1) for _ in range(40)] * 1, alpha=1e-9)
    ck(r["verdict"] == "NOT-A-PASS", "a series that does not pass is not judged")
    ck(not dominates({"base": 3, "drop": 1, "half": 9, "trim": 9}, {"base": 2, "drop": 2, "half": 1, "trim": 1}),
       "deeper on 3 axes but shallower on one is not domination")
    ab = ablate([1.0] * 19 + [100.0])
    ck(ab["p_drop"] == 0.0 and ab["p_base"] > 0.1, "drop removes the best trade (rest constant positive)")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--pass-col", default="pass")
    ap.add_argument("--ret-col", default="ret")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--nulls", type=int, default=200)
    ap.add_argument("--share", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.csv:
        ap.error("give a CSV of trades (pass, ret columns, time order) or --selftest")
    groups: OrderedDict = OrderedDict()
    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            groups.setdefault(row[a.pass_col], []).append(float(row[a.ret_col]))
    res = OrderedDict((k, anatomy(v, a.alpha, a.nulls, a.share, a.seed)) for k, v in groups.items())
    print(render(res))
    return 3 if any(r["verdict"] == "NULL-LIKE" for r in res.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
