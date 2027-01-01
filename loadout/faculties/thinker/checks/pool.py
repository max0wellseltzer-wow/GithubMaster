#!/usr/bin/env python3
"""pool.py: which way of adding up several tests holds when the tests are not independent?

    python3 pool.py tournament [--k 10] [--worlds 4000]      every way at every strength of dependence
    python3 pool.py combine P1 P2 P3 ...                     the ways that hold, on your own p values
    python3 pool.py --selftest

Ways: fisher, stouffer, bonferroni, holm-simes (simes), cauchy, harmonic, e-mean (the mean of 1/(2*sqrt(p)), a bet that
needs 1/p of 20), and best (the smallest p as it stands, the usual mistake). Worlds: k tests on the same matter with a
shared part (one common shock, neighbours in a chain, half of them turned against the rest). Counted are false alarms at
1 in 20 in worlds with nothing in them, and finds in worlds with one strong test or with all a little true.
"""
import math, random, statistics as st, sys
N = st.NormalDist(); sf = lambda z: math.erfc(z / 2**.5) / 2
def chi2_even(x, k):   # in logs, so that hundreds of p values do not fall to 0
    t = [i * math.log(x / 2) - math.lgamma(i + 1) for i in range(k)] if x else [0.0]; m = max(t); return min(1.0, math.exp(min(0.0, m - x / 2 + math.log(sum(math.exp(y - m) for y in t)))))
def tame(ps):   # a p of exactly 1 is usual in exact tests; it must not drown the rest
    top = 1 - 1 / max(2, 2 * len(ps)); return [min(x, top) if x == 1 else x for x in ps]
def simes(p): q = sorted(p); return min(1.0, min(len(q) * x / (i + 1) for i, x in enumerate(q)))
def harmonic(p): k = len(p); h = k / sum(1 / x for x in p); return min(1.0, h * (math.e * math.log(k) if k > 2 else 2))
WAYS = {"fisher": lambda p: chi2_even(-2 * sum(map(math.log, p)), len(p)), "stouffer": lambda p: sf(sum(N.inv_cdf(1 - x) if x > 1e-15 else 8 for x in tame(p)) / len(p)**.5), "bonferroni": lambda p: min(1.0, len(p) * min(p)), "simes": simes,
        "cauchy": lambda p: .5 - math.atan(sum(math.tan((.5 - x) * math.pi) if x > 1e-15 else 1 / (x * math.pi) for x in tame(p)) / len(p)) / math.pi, "harmonic": harmonic, "e-mean": lambda p: min(1.0, len(p) / sum(.5 / x**.5 for x in p)), "best": min}
HOLDS = ("bonferroni", "harmonic", "e-mean")   # proven for every dependence


def world(r, k, rho, kind, shift):
    c = r.gauss(0, 1); e = [r.gauss(0, 1) for _ in range(k)]; a, b = rho**.5, (1 - rho)**.5
    if kind == "chain":
        z = [e[0]]
        for x in e[1:]: z.append(rho * z[-1] + (1 - rho * rho)**.5 * x)
    else: z = [a * c * (-1 if kind == "against" and i % 2 else 1) + b * x for i, x in enumerate(e)]
    return [min(1 - 1e-16, max(1e-300, sf(x + shift[i]))) for i, x in enumerate(z)]


def rate(way, k, rho, kind, shift, n, seed): r = random.Random(seed); return sum(WAYS[way](world(r, k, rho, kind, shift)) <= .05 for _ in range(n)) / n


def tournament(k=10, n=4000):
    out = {}
    for kind, rhos in (("shared", (0, .3, .6, .9)), ("chain", (.5, .9)), ("against", (.6,))):
        for rho in rhos:
            for w in WAYS: out[w, kind, rho] = rate(w, k, rho, kind, [0] * k, n, f"{kind}{rho}")
    for name, shift in (("one strong", [4] + [0] * (k - 1)), ("all weak", [1.0] * k)):
        for w in WAYS: out[w, name, .3] = rate(w, k, .3, "shared", shift, n, name)
    return out


def table(o):
    cols = list(dict.fromkeys((b, c) for _, b, c in o)); print("way         " + "".join(f"{b + ' ' + format(c, 'g'):>16}" for b, c in cols) + "   worst")
    for w in WAYS: worst = max(o[(w, *c)] for c in cols if c[0] in ("shared", "chain", "against")); print(f"{w:12}" + "".join(f"{o[(w, *c)]:16.3f}" for c in cols) + f"   {worst:.3f} {'holds' if worst <= .06 else 'BREAKS'}")


def selftest():
    o = tournament(10, 1500); bad = []; near = lambda w, x: abs(o[w, "shared", 0] - x) < 4 * (x * (1 - x) / 1500)**.5
    for w, x in (("fisher", .05), ("stouffer", .05), ("simes", .05), ("cauchy", .05), ("bonferroni", 1 - .995**10), ("best", 1 - .95**10)): near(w, x) or bad.append(f"{w} gives {o[w, 'shared', 0]:.3f} for independent tests, {x:.3f} is known")
    for w in HOLDS: max(o[w, k, r] for x, k, r in o if x == w and k in ("shared", "chain", "against")) <= .068 or bad.append(f"{w} should hold for every dependence")
    for w in ("fisher", "stouffer"): o[w, "shared", .9] > .15 or bad.append(f"{w} should break when tests repeat each other")
    if abs(WAYS["fisher"]([.05, .05]) - .0174787) > 1e-5: bad.append("fisher is off the textbook value")
    for w in WAYS:
        for p in ([1, 1e-3], [1.0] * 8, [(i + .5) / 800 for i in range(800)], [1, 1e-7, 1]):
            v = WAYS[w](p); 0 <= v <= 1 and (w in ("best", "fisher", "stouffer") or p[-1] != 1 or 1e-7 not in p or v < .01) and (w == "best" or max(p) - min(p) < .99 or len(p) < 800 or v > .2) or bad.append(f"{w} gives {v} for {len(p)} p values that begin {p[:3]}")
    print("\n".join(bad)); print("selftest: " + ("FAIL" if bad else "PASS")); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda n, d: int(a[a.index(n) + 1]) if n in a else d
    if a == ["--selftest"]: sys.exit(selftest())
    if a[:1] == ["tournament"]: table(tournament(opt("--k", 10), opt("--worlds", 4000))); sys.exit()
    if a[:1] != ["combine"] or len(a) < 3: print(__doc__); sys.exit(2)
    p = [float(x.replace(",", ".")) for x in a[1:]]
    if not all(0 < x <= 1 for x in p): sys.exit("each p must lie above 0 and at most 1")
    print(f"{'SOMETHING IS THERE' if min(1, len(p) * min(p)) <= .05 else 'NOTHING SHOWN'}: the smallest p times the number of tests is {min(1, len(p) * min(p)):.4g}. That one line is enough; the rest is for comparison.")
    for w in HOLDS: print(f"{w:11} {WAYS[w](p):.4g}   holds however the tests hang together")
    for w in ("cauchy", "simes"): print(f"{w:11} {WAYS[w](p):.4g}   holds nearly always: see tournament")
    for w in ("fisher", "stouffer"): print(f"{w:11} {WAYS[w](p):.4g}   only when the tests share nothing")
