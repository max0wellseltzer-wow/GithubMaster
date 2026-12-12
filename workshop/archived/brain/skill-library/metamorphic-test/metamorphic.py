"""metamorphic - test a function whose right answer you do not know (backs the metamorphic-test skill).

Codon redundancy: many different codons spell the same amino acid, so many different inputs must give the same
protein. Metamorphic testing (T.Y. Chen, Cheung & Yiu 1998; Segura et al. 2016 survey) uses exactly that: when
the correct output of f(x) is unknown (no oracle), you can still know how f(T(x)) must RELATE to f(x). A Sharpe
ratio must not change when returns are scaled by 2; a mean must move by c when every input moves by c; a
volatility must not care about the order of returns. Violating a relation proves a bug without an oracle.

Built-in relations for f: list[float] -> float (pick the ones your function should obey):
    scale-invariance      f(c*x) == f(x)            c > 0     (Sharpe, correlation, z-scores' ranks)
    scale-equivariance    f(c*x) == c*f(x)          c > 0     (mean, median, std, max)
    permutation-invariance f(shuffle(x)) == f(x)              (any order-free statistic)
    shift-equivariance    f(x + c) == f(x) + c                (mean, median, quantiles)
    shift-invariance      f(x + c) == f(x)                    (std, variance, range)
    reversal              f(reversed(x)) == f(x)              (order-free stats; NOT trend/EWMA)
    duplication           f(x + x) == f(x)                    (mean, quantiles, max; NOT sum or n-dependent stats)
    monotonicity          x' >= x elementwise => f(x') >= f(x) (mean, sum, max, quantiles)
Custom relations: Relation(name, transform(x, rng) -> (x2, param), holds(fx, fx2, param) -> bool).

A violation is shrunk (drop elements, then round values toward small integers) to the smallest input that still
fails, so the counter-example is readable. An exception raised by f counts as a violation.

    from metamorphic import check, BUILTIN
    rep = check(my_stat, ["scale-equivariance", "shift-equivariance", "permutation-invariance"], trials=300)
    rep["violations"]   # [{relation, input, transformed, param, f_x, f_x2, shrunk_len}]
    python metamorphic.py path/to/module.py:func rel1,rel2,...
    python metamorphic.py --selftest
"""
from __future__ import annotations

import importlib.util
import math
import random
import sys
from collections import namedtuple

Relation = namedtuple("Relation", "name transform holds")


def _close(a, b, tol=1e-7):
    if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return a == b
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def _pos(rng):
    return rng.choice([0.5, 2.0, 3.0, 10.0, rng.uniform(0.1, 20.0)])


def _shift(rng):
    return rng.choice([1.0, -1.0, 5.0, rng.uniform(-50.0, 50.0)])


def _perm(x, rng):
    y = list(x)
    rng.shuffle(y)
    return y, None


def _bump(x, rng):
    return [v + (abs(rng.gauss(0, 1)) if rng.random() < 0.5 else 0.0) for v in x], None


BUILTIN = {
    "scale-invariance": Relation("scale-invariance", lambda x, r: (lambda c: ([c * v for v in x], c))(_pos(r)),
                                 lambda a, b, c: _close(a, b)),
    "scale-equivariance": Relation("scale-equivariance", lambda x, r: (lambda c: ([c * v for v in x], c))(_pos(r)),
                                   lambda a, b, c: _close(c * a, b)),
    "permutation-invariance": Relation("permutation-invariance", _perm, lambda a, b, c: _close(a, b)),
    "shift-equivariance": Relation("shift-equivariance", lambda x, r: (lambda c: ([v + c for v in x], c))(_shift(r)),
                                   lambda a, b, c: _close(a + c, b)),
    "shift-invariance": Relation("shift-invariance", lambda x, r: (lambda c: ([v + c for v in x], c))(_shift(r)),
                                 lambda a, b, c: _close(a, b)),
    "reversal": Relation("reversal", lambda x, r: (list(reversed(x)), None), lambda a, b, c: _close(a, b)),
    "duplication": Relation("duplication", lambda x, r: (list(x) + list(x), None), lambda a, b, c: _close(a, b)),
    "monotonicity": Relation("monotonicity", _bump, lambda a, b, c: b >= a - 1e-9 * max(1.0, abs(a))),
}


def _gen(rng, min_len, max_len):
    n = rng.randint(min_len, max_len)
    kind = rng.random()
    if kind < 0.4:
        return [rng.gauss(0, 1) for _ in range(n)]
    if kind < 0.7:
        return [float(rng.randint(-5, 5)) for _ in range(n)]
    return [rng.uniform(-100, 100) for _ in range(n)]


def _fails(f, rel, x, rng, tries=1):
    """Return (x2, param, fx, fx2, err) for a failing attempt, else None."""
    for _ in range(tries):
        x2, param = rel.transform(list(x), rng)
        try:
            fx, fx2 = f(list(x)), f(list(x2))
            if not rel.holds(fx, fx2, param):
                return x2, param, fx, fx2, None
        except Exception as e:                       # an exception is a violation too
            return x2, param, None, None, f"{type(e).__name__}: {e}"
    return None


def _cx(v):
    """Complexity order for shrinking: integers before fractions, then smaller magnitude, then positive."""
    return (v != round(v), abs(v), v < 0)


def _shrink(f, rel, x, rng, min_len, tries=8):
    cur = list(x)
    changed = True
    while changed:
        changed = False
        for i in range(len(cur)):
            if len(cur) <= min_len:
                break
            cand = cur[:i] + cur[i + 1:]
            if _fails(f, rel, cand, rng, tries):
                cur, changed = cand, True
                break
        if changed:
            continue
        for i, v in enumerate(cur):
            for simpler in (0.0, 1.0, -1.0, float(round(v))):
                if _cx(simpler) >= _cx(v):            # strictly simpler only, so shrinking terminates
                    continue
                cand = cur[:i] + [simpler] + cur[i + 1:]
                if _fails(f, rel, cand, rng, tries):
                    cur, changed = cand, True
                    break
            if changed:
                break
    return cur


def check(f, relations, trials=200, min_len=1, max_len=20, seed="metamorphic/check"):
    rels = []
    for r in relations:
        if isinstance(r, Relation):
            rels.append(r)
        elif r in BUILTIN:
            rels.append(BUILTIN[r])
        else:
            raise ValueError(f"unknown relation '{r}'; built-ins are {sorted(BUILTIN)} (or pass a Relation)")
    if not rels:
        raise ValueError("name at least one relation")
    rng = random.Random(seed)
    out = {"trials": trials, "relations": [r.name for r in rels], "violations": [], "held": []}
    for rel in rels:
        hit = None
        for _ in range(trials):
            x = _gen(rng, min_len, max_len)
            if _fails(f, rel, x, rng):
                hit = x
                break
        if hit is None:
            out["held"].append(rel.name)
            continue
        small = _shrink(f, rel, hit, rng, min_len)
        res = _fails(f, rel, small, rng, 50) or _fails(f, rel, hit, rng, 50)
        x2, param, fx, fx2, err = res
        out["violations"].append({"relation": rel.name, "input": small, "transformed": x2, "param": param,
                                  "f_x": fx, "f_x2": fx2, "error": err, "original_len": len(hit),
                                  "shrunk_len": len(small)})
    return out


def _reflect(path):
    """Arithmetic mirror about the entry price: a long on 2*entry - P earns exactly what a short on P earns."""
    e = path[0]
    return [2 * e - p for p in path]


def _price_path(rng, n_min=4, n_max=30):
    p, out = 100.0, [100.0]
    for _ in range(rng.randint(n_min, n_max) - 1):
        p = min(150.0, max(50.0, p * (1 + rng.uniform(-0.05, 0.05))))
        out.append(round(p, 4))
    return out


def _as3(r):
    return tuple(r) + (None,) * (3 - len(r)) if isinstance(r, (tuple, list)) else (r, None, None)


def check_side_mirror(trade, configs, cover=(), trials=200, seed="metamorphic/side-mirror"):
    """Side mirror for a trade scorer (2026-10-21, tv-tests errata E23: shorts scored as entry/exit - 1 instead of
    1 - exit/entry, fixed in one exit and missed in the time-limit exit, L5556-L5762).
    trade(path, side, **cfg) -> (return, exit_reason, exit_index); path[0] is the entry price, side "long"/"short".
    Two relations, per config (each config is meant to drive one exit branch):
      same-path  when long and short on P exit at the same bar:   short(P) == -long(P)
      reflected  when short on P and long on 2*entry - P exit alike: short(P) == long(2*entry - P)
                 (exact for stops / targets / time limits set symmetrically about the entry price)
    Every reason in `cover` must be compared at least once - an exit branch never compared is a violation."""
    rng = random.Random(seed)
    viol, seen = [], {}
    for cfg in configs:
        for _ in range(trials):
            P = _price_path(rng)
            try:
                L, S, R = (_as3(trade(list(P), "long", **cfg)), _as3(trade(list(P), "short", **cfg)),
                           _as3(trade(_reflect(P), "long", **cfg)))
            except Exception as e:
                viol.append({"relation": "exception", "cfg": cfg, "path": P, "why": f"{type(e).__name__}: {e}"})
                break
            bad = None
            if L[1:] == S[1:] and L[2] is not None:
                seen[S[1]] = seen.get(S[1], 0) + 1
                if not _close(S[0], -L[0]):
                    bad = ("same-path", f"short {S[0]!r} != -long {-L[0]!r}")
            if bad is None and S[1:] == R[1:]:
                seen[S[1]] = seen.get(S[1], 0) + 1
                if not _close(S[0], R[0]):
                    bad = ("reflected", f"short {S[0]!r} != long-on-mirror {R[0]!r}")
            if bad:
                viol.append({"relation": bad[0], "cfg": cfg, "reason": S[1], "path": P, "why": bad[1]})
                break
    for r in cover:
        if not seen.get(r):
            viol.append({"relation": "coverage", "cfg": None, "reason": r, "path": None,
                         "why": f"exit branch {r!r} was never compared - add a config that drives it"})
    return {"compared": seen, "violations": viol}


def report(rep) -> str:
    out = [f"{len(rep['relations'])} relation(s) x {rep['trials']} random inputs"]
    for name in rep["held"]:
        out.append(f"  held      {name}")
    for v in rep["violations"]:
        why = v["error"] or f"f(x) = {v['f_x']!r}, f(T(x)) = {v['f_x2']!r}"
        out.append(f"  VIOLATED  {v['relation']}: x = {v['input']} (shrunk from {v['original_len']}), "
                   f"param {v['param']!r} -> {why}")
    out.append("VERDICT: " + ("all relations held (not a proof of correctness)" if not rep["violations"]
                              else f"{len(rep['violations'])} relation(s) violated - a bug, or a relation that "
                                   "does not apply to this function"))
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}

    def mean(x):
        return sum(x) / len(x)

    def std(x):
        m = mean(x)
        return math.sqrt(sum((v - m) ** 2 for v in x) / len(x))

    def mean_off_by_one(x):                       # planted: divides by n + 1
        return sum(x) / (len(x) + 1)

    def mean_drops_last(x):                       # planted: forgets the last element (order-dependent)
        return sum(x[:-1]) / max(1, len(x) - 1)

    def ewma(x, a=0.3):                           # order-dependent BY DESIGN
        s = x[0]
        for v in x[1:]:
            s = a * v + (1 - a) * s
        return s

    good = check(mean, ["shift-equivariance", "scale-equivariance", "permutation-invariance", "reversal",
                        "duplication", "monotonicity"])
    ok["correct mean() satisfies shift / scale / permutation / reversal / duplication / monotonicity"] = not good["violations"]
    ok["correct std() satisfies shift-invariance and scale-equivariance"] = not check(std, ["shift-invariance",
                                                                                            "scale-equivariance"])["violations"]
    ok["relations discriminate: std() violates shift-equivariance"] = bool(check(std, ["shift-equivariance"])["violations"])
    b1 = check(mean_off_by_one, ["shift-equivariance"])
    v1 = b1["violations"][0] if b1["violations"] else {}
    ok["planted off-by-one mean is caught, counter-example shrunk to 1 element"] = v1.get("shrunk_len") == 1
    b2 = check(mean_drops_last, ["permutation-invariance"])
    v2 = b2["violations"][0] if b2["violations"] else {}
    ok["planted order-dependent mean is caught with a <= 2-element counter-example"] = 0 < v2.get("shrunk_len", 99) <= 2
    ok["EWMA (order-dependent by design) violates reversal"] = bool(check(ewma, ["reversal"])["violations"])
    crash = check(lambda x: sum(x) / (len(x) - 1), ["duplication"])
    ok["an exception (n = 1 division by zero) counts as a violation"] = any(v["error"] for v in crash["violations"])
    try:
        check(mean, ["scale-invarience"])
        ok["planted typo in a relation name is rejected"] = False
    except ValueError:
        ok["planted typo in a relation name is rejected"] = True
    # ---- side mirror (E23, 2026-10-21)
    def strat(P, side, stop=None, target=None, limit=None, bug=None):
        e = P[0]

        def r(x):
            return x / e - 1 if side == "long" else 1 - x / e

        def score(x, why):
            if side == "short" and bug == why:
                return e / x - 1                       # the E23 shape: entry/exit - 1
            return r(x)
        for i in range(1, len(P)):
            if stop and r(P[i]) <= -stop:
                return score(P[i], "stop"), "stop", i
            if target and r(P[i]) >= target:
                return score(P[i], "target"), "target", i
            if limit and i >= limit:
                return score(P[i], "time"), "time", i
        return score(P[-1], "end"), "end", len(P) - 1

    cfgs = [{"stop": 0.03}, {"target": 0.04}, {"limit": 3}]
    cov = ("stop", "target", "time")
    sm = check_side_mirror(strat, cfgs, cov)
    ok["side mirror: correct scorer holds on stop, target and time exits"] = not sm["violations"] and \
        all(sm["compared"].get(c) for c in cov)
    sm_t = check_side_mirror(lambda P, s, **k: strat(P, s, bug="time", **k), cfgs, cov)
    ok["side mirror: planted E23 in the time-limit exit only is caught (same-path)"] = any(
        v["relation"] == "same-path" and v["reason"] == "time" for v in sm_t["violations"])
    sm_s = check_side_mirror(lambda P, s, **k: strat(P, s, bug="stop", **k), cfgs, cov)
    ok["side mirror: planted E23 in the stop exit only is caught (reflected path)"] = any(
        v["relation"] == "reflected" and v["reason"] == "stop" for v in sm_s["violations"])
    ok["side mirror: an exit branch no config drives is a coverage violation"] = any(
        v["relation"] == "coverage" and v["reason"] == "target"
        for v in check_side_mirror(strat, [{"stop": 0.03}, {"limit": 3}], cov)["violations"])
    e23 = check_side_mirror(lambda P, s: ((P[-1] / P[0] - 1) if s == "long" else (P[0] / P[-1] - 1), "end",
                                          len(P) - 1), [{}], ("end",))
    fixed = check_side_mirror(lambda P, s: ((P[-1] / P[0] - 1) if s == "long" else (1 - P[-1] / P[0]), "end",
                                            len(P) - 1), [{}], ("end",))
    ok["side mirror: entry/exit-1 is flagged, 1-exit/entry holds (the E23 pair)"] = bool(e23["violations"]) and \
        not fixed["violations"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  mean(): 6/6 relations held over {good['trials']} inputs each; off-by-one caught at x = {v1.get('input')} "
          f"(f = {v1.get('f_x')}, shifted by {v1.get('param')} -> {v1.get('f_x2')})")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if len(argv) >= 2 and ":" in argv[0]:
        path, func = argv[0].rsplit(":", 1)
        spec = importlib.util.spec_from_file_location("mt_target", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        rep = check(getattr(mod, func), argv[1].split(","))
        print(report(rep))
        return 1 if rep["violations"] else 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
