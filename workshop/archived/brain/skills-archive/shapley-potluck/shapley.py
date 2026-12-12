"""shapley - split a strategy's total result fairly among its components (filters, signals, rules): Shapley values.

v(S) = the result (Sharpe, excess, hit rate...) with exactly the components in S switched on. Each component's
Shapley value is its marginal contribution v(S + i) - v(S) averaged over every order in which components could be
added; the values sum exactly to v(all) - v(none) (efficiency). Shown beside two naive attributions that do not
add up: SOLO (v({i}) - v(none)) and LAST-IN (v(all) - v(all - i)) - the gap between them is the interaction.

Inputs: a CSV with one 0/1 column per component and a value column, one row per subset (all 2^n rows needed for
the exact value), or a Python evaluator file.py:func(frozenset_of_names) -> float (exact up to 12 components,
seeded permutation sampling with a standard error beyond).

    python shapley.py runs.csv --value sharpe [--components rsi,vol,trend]
    python shapley.py --eval strat.py:value --components a,b,c,d [--samples 2000 --seed 1]
    python shapley.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import itertools
import math
import random
import sys


def exact(names: list, v) -> dict:
    n = len(names)
    cache = {}

    def val(S):
        if S not in cache:
            cache[S] = float(v(S))
        return cache[S]

    phi = {}
    for i in names:
        others = [x for x in names if x != i]
        tot = 0.0
        for r in range(n):
            w = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
            for S in itertools.combinations(others, r):
                S = frozenset(S)
                tot += w * (val(S | {i}) - val(S))
        phi[i] = tot
    return phi


def sampled(names: list, v, samples: int = 2000, seed: int = 1) -> tuple:
    rng = random.Random(seed)
    acc = {i: [] for i in names}
    cache = {}

    def val(S):
        if S not in cache:
            cache[S] = float(v(S))
        return cache[S]

    for _ in range(samples):
        order = names[:]
        rng.shuffle(order)
        S = frozenset()
        prev = val(S)
        for i in order:
            S = S | {i}
            cur = val(S)
            acc[i].append(cur - prev)
            prev = cur
    phi = {i: sum(a) / len(a) for i, a in acc.items()}
    se = {i: math.sqrt(sum((x - phi[i]) ** 2 for x in a) / (len(a) - 1) / len(a)) for i, a in acc.items()}
    return phi, se


def attribute(names: list, v, samples: int = 2000, seed: int = 1) -> dict:
    full, empty = frozenset(names), frozenset()
    if len(names) <= 12:
        phi, se = exact(names, v), None
    else:
        phi, se = sampled(names, v, samples, seed)
    vf, ve = float(v(full)), float(v(empty))
    rows = [{"component": i, "shapley": phi[i], "se": se[i] if se else 0.0,
             "solo": float(v(frozenset([i]))) - ve, "last_in": vf - float(v(full - {i}))} for i in names]
    return {"rows": rows, "v_all": vf, "v_none": ve, "sum_shapley": sum(phi.values()), "exact": se is None}


def table_game(path: str, value: str, components: list | None) -> tuple:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    names = components or [c for c in rows[0] if c != value]
    table = {}
    for r in rows:
        S = frozenset(c for c in names if str(r[c]).strip() in ("1", "true", "True", "on", "yes"))
        if S in table:
            raise ValueError(f"subset {sorted(S)} appears twice in {path}")
        table[S] = float(r[value])
    missing = [sorted(S) for k in range(len(names) + 1) for S in map(frozenset, itertools.combinations(names, k))
               if S not in table]
    if missing:
        raise ValueError(f"{len(missing)} of {2 ** len(names)} subsets missing (first: {missing[0]}) - exact Shapley "
                         f"needs every subset; use --eval with sampling instead")
    return names, table.__getitem__


def render(res: dict) -> str:
    out = [f"{'component':<16} {'shapley':>10} {'solo':>10} {'last-in':>10}"]
    for r in sorted(res["rows"], key=lambda r: -r["shapley"]):
        se = f" +-{r['se']:.3g}" if r["se"] else ""
        out.append(f"{r['component']:<16} {r['shapley']:>+10.4g} {r['solo']:>+10.4g} {r['last_in']:>+10.4g}{se}")
    out.append(f"v(all) {res['v_all']:.6g} - v(none) {res['v_none']:.6g} = {res['v_all'] - res['v_none']:.6g}; "
               f"sum of Shapley {res['sum_shapley']:.6g} ({'exact' if res['exact'] else 'sampled'}); "
               f"sum solo {sum(r['solo'] for r in res['rows']):.6g}, sum last-in {sum(r['last_in'] for r in res['rows']):.6g}")
    return "\n".join(out)


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    close = lambda a, b: abs(a - b) < 1e-12
    w = {"a": 0.3, "b": -0.1, "c": 0.05}
    phi = exact(list(w), lambda S: sum(w[i] for i in S))
    ck(all(close(phi[i], w[i]) for i in w), "additive game: Shapley = each weight")
    glove = lambda S: 1.0 if "L" in S and ({"R1", "R2"} & S) else 0.0
    phi = exact(["L", "R1", "R2"], glove)
    ck(close(phi["L"], 2 / 3) and close(phi["R1"], 1 / 6) and close(phi["R2"], 1 / 6), "glove game: L 2/3, R 1/6 each (textbook)")
    both = lambda S: 1.0 if {"rsi", "vol"} <= S else 0.0
    res = attribute(["rsi", "vol", "dummy"], both)
    r = {x["component"]: x for x in res["rows"]}
    ck(close(r["rsi"]["shapley"], 0.5) and close(r["dummy"]["shapley"], 0.0), "pure interaction split 0.5/0.5, dummy 0")
    ck(close(r["rsi"]["solo"], 0.0) and close(r["rsi"]["last_in"], 1.0), "solo says 0, last-in says 1: neither adds up")
    ck(close(res["sum_shapley"], res["v_all"] - res["v_none"]), "efficiency: Shapley sums to v(all) - v(none)")
    names = [f"f{i}" for i in range(14)]
    wt = {n: (i - 6) / 10 for i, n in enumerate(names)}
    game = lambda S: sum(wt[i] for i in S) + (0.4 if {"f0", "f1"} <= S else 0.0)
    res = attribute(names, game, samples=1500, seed=2)
    r = {x["component"]: x for x in res["rows"]}
    ck(not res["exact"] and abs(r["f0"]["shapley"] - (wt["f0"] + 0.2)) < 4 * r["f0"]["se"] + 1e-9
       and close(r["f5"]["shapley"], wt["f5"]), "14 components: sampled estimate within 4 SE of the exact answer")
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "runs.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(["L", "R1", "R2", "val"])
            for bits in itertools.product((0, 1), repeat=3):
                S = {n for n, b in zip(["L", "R1", "R2"], bits) if b}
                wr.writerow([*bits, glove(S)])
        names, v = table_game(str(p), "val", None)
        ck(close(exact(names, v)["L"], 2 / 3), "CSV of all 8 subsets reproduces the glove game")
        lines = p.read_text(encoding="utf-8").splitlines()
        p.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        try:
            table_game(str(p), "val", None)
            ck(False, "a missing subset row is refused")
        except ValueError:
            ck(True, "a missing subset row is refused")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--value", default="value")
    ap.add_argument("--components")
    ap.add_argument("--eval", dest="evaluator")
    ap.add_argument("--samples", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    comps = a.components.split(",") if a.components else None
    if a.evaluator:
        if not comps:
            ap.error("--eval needs --components")
        path, _, func = a.evaluator.rpartition(":")
        s = importlib.util.spec_from_file_location("_shapley_eval", path)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        names, v = comps, getattr(m, func)
    elif a.csv:
        names, v = table_game(a.csv, a.value, comps)
    else:
        ap.error("give a CSV of subsets, --eval file.py:func, or --selftest")
    print(render(attribute(names, v, a.samples, a.seed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
