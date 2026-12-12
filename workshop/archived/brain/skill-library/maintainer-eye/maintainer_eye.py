"""maintainer_eye - sit in the chair of whoever maintains this python code in six months and score each function out
of 100: penalties for length, nesting depth, magic numbers, missing docstrings, bare excepts, hardcoded paths,
one-letter names and wide fan-out, with fan-in shown so the most-depended-on bad function stands out (backs the
maintainer-eye skill). The weights are a house heuristic, printed with every penalty.

    python maintainer_eye.py <module.py> [--opt max_lines=30] [--json]
    python maintainer_eye.py --selftest
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"code"}
OK_NUMS = {0, 1, -1, 2, 100}
OK_SHORT = {"i", "j", "k", "n", "x", "y", "_", "f", "e"}
NEST = (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.AsyncFor, ast.AsyncWith)


def depth(node, d=0) -> int:
    return max([d] + [depth(c, d + isinstance(c, NEST)) for c in ast.iter_child_nodes(node)])


def audit(fn, max_lines: int, callers: int) -> dict:
    pen = []
    lines = (getattr(fn, "end_lineno", fn.lineno) - fn.lineno + 1)
    if lines > max_lines:
        pen.append((lines - max_lines, f"{lines} lines (> {max_lines})"))
    nd = depth(fn)
    if nd > 3:
        pen.append((10 * (nd - 3), f"nesting depth {nd}"))
    defaults = {id(d) for d in fn.args.defaults}
    magic = sorted({repr(n.value) for n in ast.walk(fn) if isinstance(n, ast.Constant)
                    and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)
                    and n.value not in OK_NUMS and id(n) not in defaults})
    if magic:
        pen.append((5 * len(magic), f"magic numbers {magic}"))
    if not ast.get_docstring(fn):
        pen.append((10, "no docstring"))
    if any(isinstance(n, ast.ExceptHandler) and n.type is None for n in ast.walk(fn)):
        pen.append((15, "bare except"))
    paths = sorted({n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and " " not in n.value and len(n.value) > 2       # a sentence with a slash is not a path
                    and ("/" in n.value or "\\" in n.value or n.value.rsplit(".", 1)[-1] in ("csv", "json", "txt", "db"))})
    if paths:
        pen.append((10, f"hardcoded paths {paths}"))
    short = sorted({a.arg for a in fn.args.args if len(a.arg) == 1 and a.arg not in OK_SHORT}
                   | {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
                      and len(n.id) == 1 and n.id not in OK_SHORT})
    if short:
        pen.append((2 * len(short), f"one-letter names {short}"))
    calls = {n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "?")
             for n in ast.walk(fn) if isinstance(n, ast.Call)}
    if len(calls) > 7:
        pen.append((3 * (len(calls) - 7), f"fan-out {len(calls)} callees"))
    return {"name": fn.name, "score": max(0, 100 - sum(p for p, _ in pen)), "penalties": [w for _, w in pen],
            "lines": lines, "fan_in": callers, "fan_out": len(calls)}


def apply(subject, kind=None, max_lines=30, **opts) -> dict:
    kind, src = load_subject(subject, kind or ("code" if isinstance(subject, str) and "def " in subject else None))
    if kind not in KINDS:
        raise ValueError(f"maintainer-eye reads python code, not {kind}")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise ValueError(f"not parseable python: {e}") from e
    fns = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fns:
        raise ValueError("no functions to score")
    called = [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    rows = [audit(fn, int(max_lines), called.count(fn.name)) for fn in fns]
    f = [{"what": f"{r['name']}(): {r['score']}/100, fan-in {r['fan_in']}"
                  + (" - " + "; ".join(r["penalties"]) if r["penalties"] else " - nothing to fix"), **r}
         for r in sorted(rows, key=lambda r: (r["score"], -r["fan_in"]))]
    mean_score = sum(r["score"] for r in rows) / len(rows)
    risk = min(rows, key=lambda r: (r["score"] - 10 * r["fan_in"], r["name"]))
    summary = (f"module score {mean_score:.0f}/100 over {len(rows)} function(s); fix first: {risk['name']}() "
               f"({risk['score']}/100, {risk['fan_in']} caller(s))")
    return view("maintainer-eye", kind, f, summary, module_score=round(mean_score, 1), fix_first=risk["name"])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["code"], kind="code")
    by = {x["name"]: x for x in v["findings"]}
    ok["probe code: score() is docked for magic number 3.7 and no docstring, not for default k=42"] = (
        any("3.7" in p for p in by["score"]["penalties"]) and "no docstring" in by["score"]["penalties"]
        and not any("42" in p for p in by["score"]["penalties"]))
    ok["probe code: main() is docked for the hardcoded 'x.csv'"] = any("x.csv" in p for p in by["main"]["penalties"])
    ok["probe code: load() and score() each have fan-in 1"] = by["load"]["fan_in"] == 1 and by["score"]["fan_in"] == 1
    good = apply('def add(a_val, b_val):\n    """Sum two numbers."""\n    return a_val + b_val\n', kind="code")
    ok["planted clean documented function scores 100"] = good["findings"][0]["score"] == 100
    nested = ("def deep(rows):\n    try:\n        for r in rows:\n            if r:\n                while r:\n"
              "                    if r > 7:\n                        r -= 3\n    except:\n        pass\n")
    d = apply(nested, kind="code")["findings"][0]
    ok["planted deep nesting + bare except + magic 7, 3 lose points"] = (
        any("nesting depth" in p for p in d["penalties"]) and "bare except" in d["penalties"] and d["score"] < 60)
    ok["depth counts control blocks only"] = depth(ast.parse("def f():\n    if 1:\n        for i in x:\n            pass\n")) == 2
    refused = []
    for bad, kw in ((PROBES["series"], {}), ("x = 1\n", {"kind": "code"})):
        try:
            apply(bad, **kw)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (a series, code with no functions) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("maintainer-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
