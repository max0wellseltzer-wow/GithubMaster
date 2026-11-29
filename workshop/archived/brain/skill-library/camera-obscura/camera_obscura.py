"""camera-obscura - reconstruct the inputs a system must have seen from its outputs alone (backs camera-obscura).

    python camera_obscura.py --selftest
    python camera_obscura.py <items.json|table.csv|series|text|code.py> [--opt max_n=1000] [--json]
Fractions (0..1 columns, or % numbers in a text): the smallest sample size n such that every printed value is k/n
within its rounding - the run must have seen a multiple of n inputs. Numbers: printed precision, implied tick (gcd of
the gaps on the printed grid), input range and distinct levels. Code (ast): what it must read - files opened, env vars,
argv, stdin, URLs - plus each entry function's parameters.
"""
from __future__ import annotations

import ast
import math
import re
import sys
from functools import reduce
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, numbers_with_units, numeric_columns, report, run_cli, view  # noqa: E402

NAME = "camera-obscura"


def _dec(v: float) -> int:
    s = repr(float(v))
    return 0 if "e" in s else len(s.split(".")[1].rstrip("0")) if "." in s else 0


def implied_n(vals, decs, max_n=1000):
    """Smallest n with every value = k/n within half a unit of its printed last digit; None if none up to max_n."""
    for n in range(1, int(max_n) + 1):
        if all(abs(v - round(v * n) / n) <= 0.5 * 10 ** -d + 1e-12 for v, d in zip(vals, decs)):
            return n
    return None


def _grid(vals):
    d = max(_dec(v) for v in vals)
    ints = sorted({round(v * 10 ** d) for v in vals})
    g = reduce(math.gcd, [b - a for a, b in zip(ints, ints[1:])], 0)
    return d, (g / 10 ** d if g else None), len(ints)


def _numbers(label, vals, max_n):
    f = []
    d, tick, levels = _grid(vals)
    f.append({"what": f"{label}: range {min(vals):g}..{max(vals):g}, {levels} distinct level(s), printed to {d} decimal(s)"
                      + (f", implied tick {tick:g}" if tick else ""), "tick": tick})
    n = None
    if all(0 <= v <= 1 for v in vals) and any(v not in (0, 1) for v in vals):
        n = implied_n(vals, [max(_dec(v), d) for v in vals], max_n)
        f.append({"what": f"{label}: fractions consistent with a sample of {n} (or a multiple)" if n else
                  f"{label}: no sample size up to {max_n} reproduces these fractions - not simple k/n rates", "implied_n": n})
    return f, n, tick


def _code(src):
    f, tree = [], ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            fn = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ""
            arg = n.args[0].value if n.args and isinstance(n.args[0], ast.Constant) else None
            if fn in ("open", "read_csv", "read_text", "read_bytes", "load", "loadtxt", "read_json"):
                f.append({"what": f"line {n.lineno}: reads a file via {fn}({arg!r})" if arg else f"line {n.lineno}: reads a file via {fn}(<runtime path>)", "input": "file"})
            elif fn in ("getenv",) or (fn == "get" and "environ" in ast.dump(n.func)):
                f.append({"what": f"line {n.lineno}: reads env var {arg!r}", "input": "env"})
            elif fn == "input":
                f.append({"what": f"line {n.lineno}: reads stdin", "input": "stdin"})
        if isinstance(n, ast.Attribute) and n.attr == "argv":
            f.append({"what": f"line {n.lineno}: reads command-line argv", "input": "argv"})
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.match(r"https?://", n.value):
            f.append({"what": f"line {n.lineno}: fetches {n.value[:60]}", "input": "url"})
    called = {c.func.id for c in ast.walk(tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name not in called and n.args.args:
            f.append({"what": f"entry def {n.name}({', '.join(a.arg for a in n.args.args)}) takes caller-supplied input", "input": "param"})
    return f


def apply(subject, kind=None, max_n=1000, **opts) -> dict:
    k, v = load_subject(subject, kind)
    stats = {}
    if k in ("items", "table"):
        f = []
        for c in numeric_columns(v):
            ff, n, tick = _numbers(f"column '{c}'", [it[c] for it in v], max_n)
            f += ff
            stats[c] = {"implied_n": n, "tick": tick}
        if not f:
            raise ValueError("camera-obscura found no numeric columns to reconstruct from")
    elif k == "series":
        f, n, tick = _numbers("series", v, max_n)
        stats = {"implied_n": n, "tick": tick, "points": len(v)}
    elif k == "code":
        f = _code(v)
        stats = {"inputs": sorted({x["input"] for x in f})}
    elif k in ("text", "plan"):
        text = v if k == "text" else "\n".join(v)
        nums = numbers_with_units(text)
        pcts = [(x / 100, _dec(x) + 2) for x, u, _ in nums if u == "%" and 0 <= x <= 100]
        f = [{"what": f"input count stated: {x:g} {u}", "input": "count"} for x, u, _ in nums if u in ("rows", "row", "bars", "bar", "trades", "trade", "days", "skills")]
        n = implied_n([p for p, _ in pcts], [d for _, d in pcts], max_n) if pcts else None
        if pcts:
            f.insert(0, {"what": f"{len(pcts)} percentage(s) imply a base of at least {n} cases" if n else
                         f"{len(pcts)} percentage(s) share no base up to {max_n}", "implied_n": n})
        stats = {"implied_n": n, "percentages": len(pcts)}
        if not f:
            raise ValueError("camera-obscura found no percentages or counts in the text")
    else:
        raise ValueError(f"camera-obscura cannot read {k}")
    ns = {c: s["implied_n"] for c, s in stats.items() if isinstance(s, dict) and s.get("implied_n")}
    summ = (f"{len(f)} reconstruction(s) of the unseen inputs" + (f"; implied sample {stats.get('implied_n')}" if stats.get("implied_n") else "")
            + "".join(f"; '{c}' implies a sample of {n}" for c, n in ns.items()))
    return view(NAME, k, f, summ, **stats)


def _selftest() -> bool:
    ok = {}
    s = apply(PROBES["series"])
    ok["probe series: printed to 1 decimal, implied tick 0.1"] = abs(s["stats"]["tick"] - 0.1) < 1e-12
    c = apply(PROBES["code"])
    ok["probe code: the only outside input is the file it opens"] = c["stats"]["inputs"] == ["file"]
    rates = [{"name": n, "hit": r} for n, r in (("a", 0.333), ("b", 0.667), ("c", 0.5), ("d", 0.167))]
    ok["planted rates .333/.667/.5/.167 imply a sample of 6"] = apply(rates)["stats"]["hit"]["implied_n"] == 6
    ok["planted text: 12.5% and 37.5% imply 8 cases"] = apply("Wins were 12.5% in May and 37.5% in June.")["stats"]["implied_n"] == 8
    ok["planted series on a 0.25 grid: tick 0.25"] = apply([1.0, 1.25, 2.0, 1.75, 3.5])["stats"]["tick"] == 0.25
    ok["planted code: env var, argv and URL inputs found"] = set(apply(
        "import os, sys\ndef go():\n    k = os.getenv('KEY')\n    u = 'https://api.x.com/v1'\n    return sys.argv[1]\n")["stats"]["inputs"]) >= {"env", "argv", "url"}
    try:
        apply("no numbers at all here, just words.")
        ok["planted bad input (text with nothing to reconstruct from) is refused"] = False
    except ValueError:
        ok["planted bad input (text with nothing to reconstruct from) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
