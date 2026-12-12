"""tolerance_edge - find where an epsilon/threshold decision really flips, and test it at +-eps/2.

A decision such as `abs(a - b) <= 1e-9`, `score > 0.5` or `drift < tol` has a DECLARED edge (the number in the spec)
and a REAL edge (where the code flips). They drift apart silently: an extra epsilon added "for safety", `<` vs `<=`,
a value rounded before the compare, a tolerance applied twice. This tool:

  1. scans [declared - span, declared + span] for every change of the decision (more than one = MULTI-FLIP: a window,
     not a threshold - say so before trusting any single edge);
  2. bisects the flip to adjacent floats (the REAL edge) and reports its offset from the declared edge in units of eps;
  3. runs the eps/2 test - decide(declared - eps/2) must differ from decide(declared + eps/2);
  4. says which side the declared value itself falls on (lo side = the comparison is strict there);
  5. optionally measures one live input's margin to the real edge in eps (NEAR-TIE when under 1 eps);
  6. emits a pytest test that pins the edge at +-eps/2.

Verdicts: ON-EDGE (real edge within eps/2 of declared and the eps/2 test passes), SHIFTED (real edge more than eps/2
away), MULTI-FLIP, NO-FLIP (constant over the span).

    python tolerance_edge.py mod.py:func --declared 0.5 --eps 1e-9 [--span 1.0] [--x 0.5000000004] [--emit]
    from tolerance_edge import audit, find_flip, emit_test
    python tolerance_edge.py --selftest
`func` takes one float and returns something truthy/falsy (wrap multi-argument decisions in a one-argument function).
Exit: 0 ON-EDGE, 1 SHIFTED / MULTI-FLIP / NO-FLIP, 2 bad input.
"""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # loading a target module must not drop __pycache__ into its tree


def find_flip(decide, lo: float, hi: float, max_iter: int = 2000):
    """Bisect to two adjacent floats a < b with decide(a) != decide(b). Requires decide(lo) != decide(hi)."""
    dl, dh = bool(decide(lo)), bool(decide(hi))
    if dl == dh:
        return None
    a, b = float(lo), float(hi)
    for _ in range(max_iter):
        m = a + (b - a) / 2
        if m <= a or m >= b:
            break
        if bool(decide(m)) == dl:
            a = m
        else:
            b = m
    return {"a": a, "b": b, "below": dl, "above": dh}


def scan_flips(decide, lo: float, hi: float, n: int = 4000) -> list:
    """Grid points where the decision changes (index pairs as x values)."""
    xs = [lo + (hi - lo) * i / n for i in range(n + 1)]
    ds = [bool(decide(x)) for x in xs]
    return [(xs[i], xs[i + 1]) for i in range(n) if ds[i] != ds[i + 1]]


def audit(decide, declared: float, eps: float, span: float | None = None, x: float | None = None) -> dict:
    if not (eps > 0 and math.isfinite(eps) and math.isfinite(declared)):
        raise ValueError("need finite declared and eps > 0")
    span = span if span is not None else max(abs(declared), 1.0)
    lo, hi = declared - span, declared + span
    flips = scan_flips(decide, lo, hi)
    # a flip narrower than the grid can hide between two grid points: also probe right around declared
    near = [declared - eps * k for k in (4, 2, 1, 0.5)] + [declared] + [declared + eps * k for k in (0.5, 1, 2, 4)]
    near_changes = sum(bool(decide(near[i])) != bool(decide(near[i + 1])) for i in range(len(near) - 1))
    res = {"declared": declared, "eps": eps, "span": span, "grid_flips": len(flips)}
    below, above = bool(decide(declared - eps / 2)), bool(decide(declared + eps / 2))
    res["half_eps"] = {"below": below, "above": above, "pass": below != above}
    if len(flips) > 1 or near_changes > 1:
        res["verdict"] = "MULTI-FLIP"
        res["flips"] = flips[:10]
        return res
    if not flips and near_changes == 0:
        res["verdict"] = "NO-FLIP"
        return res
    if flips:
        a0, b0 = flips[0]
    else:
        i = next(i for i in range(len(near) - 1) if bool(decide(near[i])) != bool(decide(near[i + 1])))
        a0, b0 = near[i], near[i + 1]
    f = find_flip(decide, a0, b0)
    edge = f["b"]
    res.update(edge=edge, below_value=f["below"], above_value=f["above"], offset=edge - declared,
               offset_eps=(edge - declared) / eps,
               declared_side="lo" if bool(decide(declared)) == f["below"] else "hi")
    res["verdict"] = "ON-EDGE" if abs(edge - declared) <= eps / 2 and res["half_eps"]["pass"] else "SHIFTED"
    if x is not None:
        res["x"] = x
        res["x_value"] = bool(decide(x))
        res["x_margin_eps"] = abs(x - edge) / eps
        res["x_near_tie"] = res["x_margin_eps"] < 1
    return res


def emit_test(module: str, func: str, res: dict) -> str:
    """Pytest text pinning the edge at +-eps/2 (uses the observed values, so review before keeping)."""
    d, e = res["declared"], res["eps"]
    hb = res["half_eps"]
    return (f"from {module} import {func}\n\n\n"
            f"def test_{func}_edge_at_declared_{str(d).replace('.', '_').replace('-', 'm')}():\n"
            f"    # declared edge {d!r}, eps {e!r}: the decision must flip between declared -+ eps/2\n"
            f"    assert bool({func}({d!r} - {e!r} / 2)) is {hb['below']}\n"
            f"    assert bool({func}({d!r} + {e!r} / 2)) is {hb['above']}\n")


def format_report(res: dict) -> str:
    out = [f"declared {res['declared']!r}  eps {res['eps']!r}  span +-{res['span']!r}  -> {res['verdict']}"]
    hb = res["half_eps"]
    out.append(f"eps/2 test: decide(declared-eps/2)={hb['below']}  decide(declared+eps/2)={hb['above']}  "
               f"{'PASS' if hb['pass'] else 'FAIL (no flip inside +-eps/2)'}")
    if "edge" in res:
        out.append(f"real edge {res['edge']!r}  offset {res['offset']:+.6g} = {res['offset_eps']:+.4g} eps;  "
                   f"the declared value itself gets the {res['declared_side']}-side answer")
    if res["verdict"] == "MULTI-FLIP":
        out.append(f"{res['grid_flips']} flips on the grid (first: {res.get('flips', [])[:3]}) - a window, not an edge")
    if "x" in res:
        out.append(f"input x={res['x']!r} decided {res['x_value']} with margin {res['x_margin_eps']:.4g} eps"
                   + ("  NEAR-TIE" if res["x_near_tie"] else ""))
    return "\n".join(out)


def _load(target: str):
    path, _, fn = target.rpartition(":")
    if not path or not fn:
        raise ValueError("target must be path/to/module.py:func")
    p = Path(path).resolve()
    sys.path.insert(0, str(p.parent))
    spec = importlib.util.spec_from_file_location(p.stem, p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return p.stem, fn, getattr(mod, fn)


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    r = audit(lambda v: v > 0.5, 0.5, 1e-9)
    check("strict > 0.5 is ON-EDGE, declared value on lo side", r["verdict"] == "ON-EDGE" and r["declared_side"] == "lo")
    check("edge bisected to adjacent floats at 0.5", r["edge"] == math.nextafter(0.5, 1) or r["edge"] == 0.5)
    r2 = audit(lambda v: v >= 0.5, 0.5, 1e-9)
    check(">= puts declared on hi side", r2["verdict"] == "ON-EDGE" and r2["declared_side"] == "hi")
    r3 = audit(lambda v: v > 0.5 + 1e-6, 0.5, 1e-9)
    check("an extra 1e-6 'for safety' is SHIFTED by ~1000 eps",
          r3["verdict"] == "SHIFTED" and 990 < r3["offset_eps"] < 1010 and not r3["half_eps"]["pass"])
    r4 = audit(lambda v: abs(v - 0.5) <= 1e-9, 0.5, 1e-9)
    check("an equality window is MULTI-FLIP, not an edge", r4["verdict"] == "MULTI-FLIP")
    r4b = audit(lambda v: abs(v - (0.5 + 1.5e-9)) <= 1e-9, 0.5, 1e-9)
    check("a window narrower than the grid, off the grid points, is still MULTI-FLIP", r4b["verdict"] == "MULTI-FLIP")
    check("a constant is NO-FLIP", audit(lambda v: True, 0.5, 1e-9)["verdict"] == "NO-FLIP")
    r5 = audit(lambda v: v > 0.5, 0.5, 1e-9, x=0.5 + 3e-10)
    check("live input 0.3 eps from the edge is a NEAR-TIE", r5["x_near_tie"] and 0.2 < r5["x_margin_eps"] < 0.4)
    r6 = audit(lambda v: round(v, 6) > 0.5, 0.5, 1e-9)
    check("rounding before compare shifts the edge by ~half a unit of the 6th decimal",
          r6["verdict"] == "SHIFTED" and 400 < r6["offset_eps"] < 600)
    src = emit_test("m", "f", r)
    g ={"f": lambda v: v > 0.5}
    exec(compile(src.replace("from m import f\n", ""), "t", "exec"), g)
    test = [v for k, v in g.items() if k.startswith("test_")][0]
    try:
        test()
        ok = True
    except AssertionError:
        ok = False
    g2 = {"f": lambda v: v > 0.5 + 1e-6}
    exec(compile(src.replace("from m import f\n", ""), "t", "exec"), g2)
    try:
        [v for k, v in g2.items() if k.startswith("test_")][0]()
        red = False
    except AssertionError:
        red = True
    check("emitted test passes on the right code and goes red on the shifted code", ok and red)
    try:
        audit(lambda v: True, 0.5, 0)
        check("eps <= 0 refused", False)
    except ValueError:
        check("eps <= 0 refused", True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    args = list(argv)

    def opt(name, default=None, cast=float):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return cast(v)
        return default
    try:
        declared, eps = opt("--declared"), opt("--eps")
        span, x = opt("--span"), opt("--x")
        emit = "--emit" in args
        if emit:
            args.remove("--emit")
        if declared is None or eps is None:
            raise ValueError("--declared and --eps are required")
        mod, fn, f = _load(args[0])
        res = audit(f, declared, eps, span, x)
    except (ValueError, IndexError, OSError, AttributeError, ImportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(format_report(res))
    if emit and "edge" in res:
        print("\n# --- emitted test ---\n" + emit_test(mod, fn, res))
    return 0 if res["verdict"] == "ON-EDGE" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
