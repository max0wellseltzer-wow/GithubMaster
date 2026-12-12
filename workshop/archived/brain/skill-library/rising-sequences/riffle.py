"""riffle - audit a shuffle / permutation routine (the engine of permutation nulls) against a uniform shuffle.

The routine is called R times on 0..n-1 and four exact uniform-permutation facts are tested:
  position   every value equally likely in every position: chi-square on the n x n count table, df (n-1)^2
  rising     Bayer-Diaconis rising sequences (1 + #{v : pos(v+1) < pos(v)}): mean (n+1)/2, variance (n+1)/12
  adjacent   original neighbours (v, v+1) still adjacent and in order: mean (n-1)/n
  fixed      fixed points: mean 1, variance 1
Each test gives a two-sided p (z on the R-sample mean; the chi-square tail for position). UNDER-MIXED when any
p < alpha/4 (Bonferroni over the four), naming what the routine preserves; UNIFORM otherwise.
A rotation null or a block shuffle is SUPPOSED to keep structure - the audit then documents exactly what it keeps.

    shuffle file:  def shuffle(xs: list, rng: random.Random) -> list | None   (None = shuffled in place)
    python riffle.py my_null.py:shuffle [--n 8] [--reps 6000] [--seed 1] [--alpha 0.01]
    python riffle.py --selftest
Exit 0 UNIFORM, 3 UNDER-MIXED.
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import random
import sys


def _gammq(a: float, x: float) -> float:
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(2000):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return 1.0 - s * math.exp(-x + a * math.log(x) - gln)
    tiny = 1e-300
    b = x + 1 - a
    c, d = 1 / tiny, 1 / b
    h = d
    for i in range(1, 2000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def rising_sequences(perm: list) -> int:
    pos = [0] * len(perm)
    for i, v in enumerate(perm):
        pos[v] = i
    return 1 + sum(1 for v in range(len(perm) - 1) if pos[v + 1] < pos[v])


def adjacent_kept(perm: list) -> int:
    return sum(1 for i in range(len(perm) - 1) if perm[i + 1] == perm[i] + 1)


def fixed_points(perm: list) -> int:
    return sum(1 for i, v in enumerate(perm) if i == v)


def _z_p(vals: list, mean: float, var: float) -> tuple:
    R = len(vals)
    m = sum(vals) / R
    z = (m - mean) / math.sqrt(var / R)
    return m, math.erfc(abs(z) / math.sqrt(2))


def audit(shuffle, n: int = 8, reps: int = 6000, seed: int = 1, alpha: float = 0.01) -> dict:
    rng = random.Random(seed)
    table = [[0] * n for _ in range(n)]
    rs, adj, fx = [], [], []
    for _ in range(reps):
        xs = list(range(n))
        out = shuffle(xs, rng)
        perm = list(out) if out is not None else xs
        if sorted(perm) != list(range(n)):
            raise ValueError("the routine did not return a permutation of its input")
        for i, v in enumerate(perm):
            table[v][i] += 1
        rs.append(rising_sequences(perm))
        adj.append(adjacent_kept(perm))
        fx.append(fixed_points(perm))
    e = reps / n
    chi = sum((c - e) ** 2 / e for row in table for c in row)
    tests = {"position": (chi, _gammq((n - 1) ** 2 / 2.0, chi / 2.0), f"chi2 {chi:.1f} df {(n - 1) ** 2}")}
    m, p =_z_p(rs, (n + 1) / 2, (n + 1) / 12)
    tests["rising"] = (m, p, f"mean {m:.3f} vs {(n + 1) / 2:.3f}")
    m, p = _z_p(adj, (n - 1) / n, _succession_var(n))
    tests["adjacent"] = (m, p, f"mean {m:.3f} vs {(n - 1) / n:.3f}")
    m, p = _z_p(fx, 1.0, 1.0)
    tests["fixed"] = (m, p, f"mean {m:.3f} vs 1.000")
    bad = [k for k, v in tests.items() if v[1] < alpha / 4]
    return {"tests": tests, "verdict": "UNDER-MIXED" if bad else "UNIFORM", "bad": bad, "n": n, "reps": reps}


def _succession_var(n: int) -> float:
    """Exact variance of the number of successions (v followed directly by v+1) in a uniform permutation of n."""
    # indicators I_v for v = 0..n-2, P(I_v) = 1/n; pairs (v, v+1) overlapping: P = 1/(n(n-1)); disjoint: 1/(n(n-1))
    p1 = 1 / n
    k = n - 1
    p_pair = 1 / (n * (n - 1))
    e2 = k * p1 + k * (k - 1) * p_pair
    return e2 - (k * p1) ** 2


def render(res: dict) -> str:
    out = [f"audit of {res['reps']} shuffles of 0..{res['n'] - 1}"]
    for k, (_, p, txt) in res["tests"].items():
        out.append(f"  {k:<9} {txt:<28} p {p:.3g}" + ("   <- PRESERVED STRUCTURE" if k in res["bad"] else ""))
    out.append(f"VERDICT: {res['verdict']}" + (f" ({', '.join(res['bad'])})" if res["bad"] else ""))
    return "\n".join(out)


def _load(spec: str):
    path, _, func = spec.rpartition(":")
    s = importlib.util.spec_from_file_location(f"_riffle_{abs(hash(path))}", path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return getattr(m, func)


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    ck(rising_sequences([0, 1, 2, 3]) == 1 and rising_sequences([3, 2, 1, 0]) == 4
       and rising_sequences([0, 2, 1, 3]) == 2 and rising_sequences([1, 3, 0, 2]) == 3,
       "rising sequences by hand (identity 1, reversal n, one riffle 2, [1,3,0,2] -> 3 via positions)")
    import itertools
    perms = list(itertools.permutations(range(5)))
    succ = [adjacent_kept(list(p)) for p in perms]
    mu = sum(succ) / len(succ)
    var = sum((s - mu) ** 2 for s in succ) / len(succ)
    ck(abs(mu - 4 / 5) < 1e-12 and abs(var - _succession_var(5)) < 1e-12,
       "succession mean and variance equal the exact enumeration over all 120 permutations of 5")
    rsv = [rising_sequences(list(p)) for p in perms]
    m = sum(rsv) / 120
    ck(abs(m - 3.0) < 1e-12 and abs(sum((x - m) ** 2 for x in rsv) / 120 - 6 / 12) < 1e-12,
       "rising-sequence mean (n+1)/2 and variance (n+1)/12 match enumeration")

    def fisher_yates(xs, rng):
        rng.shuffle(xs)

    def naive_swap(xs, rng):                      # the classic biased shuffle: swap i with ANY j
        for i in range(len(xs)):
            j = rng.randrange(len(xs))
            xs[i], xs[j] = xs[j], xs[i]

    def one_riffle(xs, rng):                      # a single Gilbert-Shannon-Reeds riffle
        cut = sum(rng.random() < 0.5 for _ in xs)
        a, b, out = xs[:cut], xs[cut:], []
        while a or b:
            if rng.random() < len(a) / (len(a) + len(b)):
                out.append(a.pop(0))
            else:
                out.append(b.pop(0))
        return out

    def rotation(xs, rng):                        # a circular-shift null
        k = rng.randrange(len(xs))
        return xs[k:] + xs[:k]

    r = audit(fisher_yates, n=8, reps=4000)
    ck(r["verdict"] == "UNIFORM", "random.shuffle (Fisher-Yates) is UNIFORM")
    r = audit(naive_swap, n=6, reps=12000)
    ck(r["verdict"] == "UNDER-MIXED" and "position" in r["bad"], f"naive swap-with-any shuffle is caught: {r['bad']}")
    r = audit(one_riffle, n=8, reps=3000)
    ck(r["verdict"] == "UNDER-MIXED" and "rising" in r["bad"], f"one riffle keeps <= 2 rising sequences: {r['bad']}")
    r = audit(rotation, n=8, reps=3000)
    ck("adjacent" in r["bad"], f"a rotation null preserves neighbours: {r['bad']}")
    def lazy(xs, rng):                            # leaves the deck untouched 5% of the time
        if rng.random() >= 0.05:
            rng.shuffle(xs)

    r = audit(lazy, n=8, reps=3000)
    ck("fixed" in r["bad"], f"a shuffle that sometimes does nothing leaves fixed points: {r['bad']}")
    try:
        audit(lambda xs, rng: xs[:-1], n=5, reps=3)
        ck(False, "a routine that drops an element is refused")
    except ValueError:
        ck(True, "a routine that drops an element is refused")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("shuffle", nargs="?")
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--reps", type=int, default=6000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--alpha", type=float, default=0.01)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.shuffle:
        ap.error("give file.py:shuffle or --selftest")
    res = audit(_load(a.shuffle), a.n, a.reps, a.seed, a.alpha)
    print(render(res))
    return 3 if res["verdict"] == "UNDER-MIXED" else 0


if __name__ == "__main__":
    sys.exit(main())
