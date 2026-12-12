"""blend_law - declare an operator law, prove the checker can go red, map where the law stops holding (backs blend-law).

A law is a Python comparison over operators from a module and sampled variables, e.g.
    "ema(ema(xs, a), a) != ema(xs, a)"     "clip(clip(x, k), k) == clip(x, k)"     "sma(xs, n) <= max(xs)"
check     samples the variables (seeded) N times; PASS when every sample holds (== and != compare within --tol,
          relative, element-wise for lists), else FALSIFIED with the first counterexample.
arming    before a PASS counts, a planted wrong law must come out FALSIFIED on the same samples: by default the
          right side of the law's top comparison is nudged by (1 + 1e-3) plus 1e-3 (or give --wrong LAW). If the wrong
          law also passes, the verdict is UNARMED: the checker or the sample cannot see a violation of that size.
boundary  --knob NAME=lo:hi[:int] fixes one variable on a grid (--grid 21) and finds the knob values where the
          verdict flips PASS <-> FALSIFIED, then bisects each flip (integers exactly, floats to --bisect 30 steps).
Variable specs (repeatable --var): x=float:lo:hi  n=int:lo:hi  xs=series:LEN (a random walk of LEN floats)
          s=choice:a,b,c . The module is imported from its path (it runs, like any import); math is available.

    python blend_law.py MODULE.py --law "LAW" --var x=float:-5:5 [--var ...] [--n 500] [--seed 7] [--tol 1e-9]
                        [--wrong "LAW"] [--knob k=0:10:int] [--grid 21]
    python blend_law.py --selftest
Exit 0 PASS (armed) or a boundary map was produced, 1 FALSIFIED / UNARMED, 2 bad arguments.
"""
from __future__ import annotations

import ast
import importlib.util
import math
import random
import sys
import tempfile
from pathlib import Path


def load_module(path: str) -> dict:
    spec = importlib.util.spec_from_file_location(Path(path).stem + "_law_subject", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ns = {k: getattr(mod, k) for k in dir(mod) if not k.startswith("__")}
    ns.update({"math": math, "abs": abs, "max": max, "min": min, "sum": sum, "len": len})
    return ns


def parse_var(spec: str):
    name, _, rest = spec.partition("=")
    kind, *args = rest.split(":")
    if not name.isidentifier() or kind not in ("float", "int", "series", "choice"):
        raise ValueError(f"bad --var {spec!r}")
    return name, kind, args


def sample(rng, kind, args):
    if kind == "float":
        return rng.uniform(float(args[0]), float(args[1]))
    if kind == "int":
        return rng.randint(int(args[0]), int(args[1]))
    if kind == "series":
        n, v, out = int(args[0]), 100.0, []
        for _ in range(n):
            v *= math.exp(rng.gauss(0, 0.02))
            out.append(v)
        return out
    return rng.choice(args[0].split(","))


def close(a, b, tol) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


class _Tol(ast.NodeTransformer):
    """Rewrite a top-level == / != into _close(L, R) / not _close(L, R) so floats compare within tolerance."""
    def visit_Compare(self, node):
        if len(node.ops) == 1 and isinstance(node.ops[0], (ast.Eq, ast.NotEq)):
            call = ast.Call(func=ast.Name("_close", ast.Load()), args=[node.left, node.comparators[0]], keywords=[])
            return call if isinstance(node.ops[0], ast.Eq) else ast.UnaryOp(ast.Not(), call)
        return node


def compile_law(law: str):
    tree = ast.parse(law, mode="eval")
    if not isinstance(tree.body, ast.Compare):
        raise ValueError("a law must be a comparison (==, !=, <, <=, >, >=)")
    tree = ast.fix_missing_locations(_Tol().visit(tree))
    return compile(tree, "<law>", "eval")


def planted(law: str) -> str:
    """The default wrong law: nudge the right side of the top comparison by (1 + 1e-3) and + 1e-3."""
    tree = ast.parse(law, mode="eval")
    cmp_ = tree.body
    right = ast.get_source_segment(law, cmp_.comparators[0])
    left = ast.get_source_segment(law, cmp_.left)
    op = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}[type(cmp_.ops[0])]
    if op in ("<", "<="):
        return f"{left} {op} ({right}) - 1e-3 * abs({right}) - 1e-3"
    if op in (">", ">="):
        return f"{left} {op} ({right}) + 1e-3 * abs({right}) + 1e-3"
    return f"{left} {op} _nudge({right})"


def _nudge(v):
    if isinstance(v, (list, tuple)):
        return [_nudge(x) for x in v]
    return v * (1 + 1e-3) + 1e-3 if isinstance(v, (int, float)) else v


def holds(code, ns, samples, tol, fixed=None):
    env = dict(ns, _close=lambda a, b: close(a, b, tol), _nudge=_nudge)
    for s in samples:
        vals = dict(s, **(fixed or {}))
        try:
            if not eval(code, env, vals):
                return False, vals
        except Exception as e:                      # an exception is a counterexample, not a crash
            return False, dict(vals, _error=f"{type(e).__name__}: {e}")
    return True, None


def draw(vars_, n, seed):
    rng = random.Random(seed)
    return [{name: sample(rng, kind, args) for name, kind, args in vars_} for _ in range(n)]


def check(ns, law, vars_, n=500, seed=7, tol=1e-9, wrong=None) -> dict:
    samples = draw(vars_, n, seed)
    ok, cx = holds(compile_law(law), ns, samples, tol)
    wl = wrong or planted(law)
    wok, _ = holds(compile_law(wl), ns, samples, tol)
    verdict = "FALSIFIED" if not ok else ("UNARMED" if wok else "PASS")
    return {"verdict": verdict, "counterexample": cx, "wrong_law": wl, "wrong_law_passed": wok, "n": n}


def boundary(ns, law, vars_, knob, lo, hi, is_int, grid=21, n=200, seed=7, tol=1e-9, bisect=30) -> list:
    others = [v for v in vars_ if v[0] != knob]
    samples = draw(others, n, seed)
    code = compile_law(law)

    def at(k):
        return holds(code, ns, samples, tol, {knob: k})[0]
    if is_int:
        pts = sorted(set(int(round(lo + (hi - lo) * i / (grid - 1))) for i in range(grid)))
    else:
        pts = [lo + (hi - lo) * i / (grid - 1) for i in range(grid)]
    res = [(p, at(p)) for p in pts]
    flips = []
    for (a, va), (b, vb) in zip(res, res[1:]):
        if va == vb:
            continue
        x, y = a, b
        if is_int:
            while y - x > 1:
                m = (x + y) // 2
                if at(m) == va:
                    x = m
                else:
                    y = m
        else:
            for _ in range(bisect):
                m = (x + y) / 2
                if at(m) == va:
                    x = m
                else:
                    y = m
        flips.append({"from": "PASS" if va else "FALSIFIED", "to": "PASS" if vb else "FALSIFIED", "last": x, "first": y})
    return [{"grid": res, "flips": flips}]


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    args, o, vars_ = list(argv), {}, []
    try:
        while "--var" in args:
            i = args.index("--var")
            vars_.append(parse_var(args[i + 1]))
            del args[i:i + 2]
        for f in ("--law", "--n", "--seed", "--tol", "--wrong", "--knob", "--grid"):
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
        if len(args) != 1 or "--law" not in o or not Path(args[0]).is_file():
            raise ValueError("need MODULE.py and --law")
        ns = load_module(args[0])
        n, seed, tol = int(o.get("--n", 500)), int(o.get("--seed", 7)), float(o.get("--tol", 1e-9))
        if "--knob" in o:
            name, _, rng = o["--knob"].partition("=")
            parts = rng.split(":")
            is_int = len(parts) > 2 and parts[2] == "int"
            lo, hi = (int(parts[0]), int(parts[1])) if is_int else (float(parts[0]), float(parts[1]))
            r = boundary(ns, o["--law"], vars_, name, lo, hi, is_int, int(o.get("--grid", 21)), n, seed, tol)[0]
            print("grid: " + " ".join(f"{p:g}:{'P' if v else 'F'}" for p, v in r["grid"]))
            for f in r["flips"]:
                print(f"BOUNDARY {name}: {f['from']} up to {f['last']:g}, {f['to']} from {f['first']:g}")
            if not r["flips"]:
                print(f"NO BOUNDARY on {name} in [{lo:g}, {hi:g}] (verdict {'PASS' if r['grid'][0][1] else 'FALSIFIED'} throughout)")
            return 0
        r = check(ns, o["--law"], vars_, n, seed, tol, o.get("--wrong"))
    except (ValueError, SyntaxError, OSError, KeyError, IndexError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(f"{r['verdict']}  {o['--law']}  ({r['n']} samples)")
    if r["counterexample"]:
        print("  counterexample: " + ", ".join(f"{k}={v if not isinstance(v, list) else f'[{len(v)} values]'}"
                                               for k, v in r["counterexample"].items()))
    print(f"  planted wrong law {'PASSED (checker cannot see it)' if r['wrong_law_passed'] else 'went red'}: {r['wrong_law']}")
    return 0 if r["verdict"] == "PASS" else 1


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        m = Path(td) / "ops.py"
        m.write_text(
            "def shift(x, a):\n    return x + a\n"
            "def clip(x, k):\n    return max(-k, min(k, x))\n"
            "def sma(xs, n):\n    w = xs[-n:]\n    return sum(w) / len(w)\n"
            "def sqrt_k(v, k):\n    g = v if v > 1 else 1.0\n"
            "    for _ in range(k):\n        g = 0.5 * (g + v / g)\n    return g\n"
            "def bad_double(x):\n    return x + x + (1e-6 if x > 3 else 0.0)\n"
            "def warm(xs):\n    return [float('nan')] + list(xs[1:])\n", encoding="utf-8")
        ns = load_module(str(m))
        V = [parse_var("x=float:-5:5"), parse_var("a=float:-3:3"), parse_var("b=float:-3:3")]
        r = check(ns, "shift(shift(x, a), b) == shift(x, a + b)", V)
        ok["a true law PASSes and its planted twin goes red (armed)"] = r["verdict"] == "PASS" and not r["wrong_law_passed"]
        r2 = check(ns, "bad_double(x) == 2 * x", [parse_var("x=float:-5:5")], tol=1e-12)
        ok["a false law is FALSIFIED with a counterexample in the bad region"] = (
            r2["verdict"] == "FALSIFIED" and r2["counterexample"]["x"] > 3)
        r3 = check(ns, "bad_double(x) == 2 * x", [parse_var("x=float:-5:5")], tol=1e-2)
        ok["a tolerance too loose to see the planted nudge is UNARMED, not PASS"] = r3["verdict"] == "UNARMED"
        r4 = check(ns, "sma(xs, n) <= max(xs)", [parse_var("xs=series:30"), parse_var("n=int:1:30")])
        ok["an inequality law over a series PASSes armed"] = r4["verdict"] == "PASS"
        r5 = check(ns, "clip(clip(x, k), k) == clip(x, k)", [parse_var("x=float:-9:9"), parse_var("k=float:0:5")],
                   wrong="clip(x, k) == x")
        ok["a user-given wrong law is used for arming"] = r5["verdict"] == "PASS" and r5["wrong_law"] == "clip(x, k) == x"
        r6 = check(ns, "shift(x, 1 / k) > -1e9", [parse_var("x=float:0:1"), parse_var("k=int:0:3")])
        ok["an exception inside the law is a counterexample (k=0 divides by zero)"] = (
            r6["verdict"] == "FALSIFIED" and "_error" in r6["counterexample"])
        b = boundary(ns, "sqrt_k(v, k) ** 2 == v", [parse_var("v=float:2:50")], "k", 0, 12, True, grid=4, tol=1e-9)[0]
        f = b["flips"]
        exact = next(k for k in range(13) if all(abs(sqrt_k_ref(v, k) ** 2 - v) <= 1e-9 * max(1, v)
                                                  for v in [s["v"] for s in draw([parse_var("v=float:2:50")], 200, 7)]))
        ok["boundary bisects an integer knob to the exact flip (FALSIFIED -> PASS)"] = (
            len(f) == 1 and f[0]["from"] == "FALSIFIED" and f[0]["first"] == exact and f[0]["last"] == exact - 1)
        bf = boundary(ns, "bad_double(x) == 2 * x", [], "x", 0.0, 5.0, False, tol=1e-12)[0]["flips"]
        ok["boundary bisects a float knob near the true edge x = 3"] = (
            len(bf) == 1 and abs(bf[0]["first"] - 3.0) < 1e-6 and bf[0]["to"] == "FALSIFIED")
        rn = check(ns, "warm(xs) == warm(xs)", [parse_var("xs=series:10")])
        ok["NaN warm-up values compare equal to NaN (indicator series)"] = rn["verdict"] == "PASS"
        try:
            compile_law("shift(x, 1)")
            ok["a law that is not a comparison is refused"] = False
        except ValueError:
            ok["a law that is not a comparison is refused"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def sqrt_k_ref(v, k):
    g = v if v > 1 else 1.0
    for _ in range(k):
        g = 0.5 * (g + v / g)
    return g


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
