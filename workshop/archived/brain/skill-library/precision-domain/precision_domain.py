"""precision_domain - find the magnitude band where float64 stops agreeing with exact integer math for an operation,
then emit the guard and its test.

On 2026-10-12/13 a reference indicator (Active RSI) gave different answers for Python ints and the same values as
floats; a hand scan (find252.py) found 276 of 3000 random series differ in (2**52, 2**53] and none below, so a gate at
2**52 landed - but the scanner did not, so the next operation will be scanned by hand again. This is that scanner,
generic: f is called on a list of ints and on the same list as floats; results (scalars or sequences) are compared
EXACTLY (Python compares int and float exactly; NaN equals NaN here). Bands are (2**k, 2**(k+1)], signed values.

    python precision_domain.py --op sum --n 3 --k 40:60
    python precision_domain.py --func mymod.py:active_rsi --n 8 --k 44:56 --samples 300 --emit
    from precision_domain import scan, safe_limit, emit_guard
    python precision_domain.py --selftest
Built-in ops: identity, sum, mean, prod2 (x0*x1), diff2 (x0-x1), cumsum.
Report: per band tried / differ / first counterexample; SAFE LIMIT = 2**k of the first band that differs (all lower
bands clean on the samples tried - a sampled scan, so say "no difference seen in N samples", never "proved exact").
Exit: 0 a limit was found (or none in range), 2 bad input.
"""
from __future__ import annotations

import importlib.util
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # loading a target module must not drop __pycache__ into its tree

OPS = {
    "identity": lambda xs: list(xs),
    "sum": lambda xs: sum(xs),
    "mean": lambda xs: sum(xs) / len(xs),
    "prod2": lambda xs: xs[0] * xs[1],
    "diff2": lambda xs: xs[0] - xs[1],
    "cumsum": lambda xs: [sum(xs[:i + 1]) for i in range(len(xs))],
}


def _same(a, b) -> bool:
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)) or len(a) != len(b):
            return False
        return all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    try:
        return a == b
    except Exception:  # noqa: BLE001
        return False


def scan(f, k_lo: int, k_hi: int, n: int = 3, samples: int = 200, seed: int = 0, signed: bool = True) -> list:
    rows = []
    for k in range(k_lo, k_hi + 1):
        rng = random.Random(seed * 1000003 + k)
        differ, first, errors = 0, None, 0
        for _ in range(samples):
            xs = [rng.randint(2 ** k + 1, 2 ** (k + 1)) * (rng.choice((-1, 1)) if signed else 1) for _ in range(n)]
            try:
                a, b = f(list(xs)), f([float(x) for x in xs])
            except (OverflowError, ZeroDivisionError, ValueError):
                errors += 1
                continue
            if not _same(a, b):
                differ += 1
                if first is None:
                    first = xs
        rows.append({"k": k, "tried": samples, "differ": differ, "errors": errors, "example": first})
    return rows


def safe_limit(rows):
    for r in rows:
        if r["differ"]:
            return r["k"]
    return None


def emit_guard(k: int, name: str = "f") -> str:
    return (f"EXACT_LIMIT = 2 ** {k}   # float64 and exact ints disagree for {name} above this (precision_domain scan)\n\n\n"
            f"def _guard_exact(xs):\n"
            f"    for x in xs:\n"
            f"        if isinstance(x, int) and abs(x) > EXACT_LIMIT:\n"
            f"            raise ValueError(f\"{{x}} exceeds 2**{k}: {name} is not exact in float64 there\")\n"
            f"    return xs\n")


def emit_test(k: int, example) -> str:
    return (f"import pytest\n\n\n"
            f"def test_exact_limit_guard():\n"
            f"    _guard_exact([2 ** {k}, -2 ** {k}])            # at the limit: accepted\n"
            f"    with pytest.raises(ValueError):\n"
            f"        _guard_exact({list(example)!r})   # a counterexample the scan found\n")


def format_report(rows, label: str) -> str:
    out = [f"{label}: exact ints vs float64, band (2**k, 2**(k+1)]",
           f"{'k':>4}{'tried':>7}{'differ':>8}{'errors':>8}  first counterexample"]
    for r in rows:
        out.append(f"{r['k']:>4}{r['tried']:>7}{r['differ']:>8}{r['errors']:>8}  {r['example'] if r['example'] else ''}")
    k = safe_limit(rows)
    tot = sum(r["tried"] for r in rows if k is None or r["k"] < k)
    out.append(f"SAFE LIMIT 2**{k}: no difference seen in {tot} samples below it" if k is not None else
               f"no difference seen in {tot} samples in the scanned range")
    return "\n".join(out)


def _load(target: str):
    path, _, fn = target.rpartition(":")
    p = Path(path).resolve()
    sys.path.insert(0, str(p.parent))
    spec = importlib.util.spec_from_file_location(p.stem, p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, fn)


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    r = scan(OPS["identity"], 50, 55, n=2, samples=60)
    check("identity first differs in band 53 (odd ints above 2**53)", safe_limit(r) == 53)
    check("bands below 53 are clean", all(x["differ"] == 0 for x in r if x["k"] < 53))
    r2 = scan(OPS["prod2"], 22, 30, n=2, samples=80)
    check("a product of two ints differs once operands pass 2**26", safe_limit(r2) == 26)
    r3 = scan(OPS["sum"], 48, 54, n=2, samples=120, signed=False)
    check("a positive 2-term sum differs from band 52 (sum may pass 2**53)", safe_limit(r3) == 52)
    check("mean of floats near 2**60 is caught, example recorded",
          next(x for x in scan(OPS["mean"], 60, 60, n=3, samples=40) if x["k"] == 60)["example"] is not None)
    check("a single differing sample is enough to set the limit",
          safe_limit([{"k": 4, "differ": 0}, {"k": 5, "differ": 1}, {"k": 6, "differ": 9}]) == 5)
    check("NaN equals NaN in comparison", _same([float("nan"), 1], [float("nan"), 1.0]))
    check("a length mismatch is a difference", not _same([1, 2], [1.0]))
    k = safe_limit(r)
    g = {}
    exec(emit_guard(k, "identity"), g)
    ok = True
    try:
        g["_guard_exact"]([2 ** k, -2 ** k])
    except ValueError:
        ok = False
    try:
        g["_guard_exact"](r[[x["k"] for x in r].index(k)]["example"])
        ok = False
    except ValueError:
        pass
    check("emitted guard accepts the limit and rejects the counterexample", ok)
    compile(emit_test(k, [2 ** 53 + 1]), "t", "exec")
    check("emitted test compiles", True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    args = list(argv)

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default
    try:
        op, func = opt("--op"), opt("--func")
        n, samples = int(opt("--n", "3")), int(opt("--samples", "200"))
        k_lo, k_hi = (int(x) for x in opt("--k", "40:60").split(":"))
        if (op is None) == (func is None):
            raise ValueError("give exactly one of --op or --func")
        f = OPS[op] if op else _load(func)
        label = op or func
        rows = scan(f, k_lo, k_hi, n=n, samples=samples)
    except (ValueError, KeyError, OSError, AttributeError, ImportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(format_report(rows, label))
    k = safe_limit(rows)
    if "--emit" in args and k is not None:
        ex = next(r["example"] for r in rows if r["k"] == k)
        print("\n# --- guard ---\n" + emit_guard(k, label) + "\n# --- test ---\n" + emit_test(k, ex))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
