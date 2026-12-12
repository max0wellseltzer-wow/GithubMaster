"""trompe-l-oeil - detect results that only look like success (backs trompe-l-oeil).

    python trompe_l_oeil.py --selftest
    python trompe_l_oeil.py <items.json|table.csv|series|text|code.py> [--json]
Items/table: constant columns, placeholder values (0, -1, 42, 999, 1234, 9999, ...), a column that echoes another
(equal or an exact linear copy), placeholder strings (TODO, TBD, xxx, lorem, N/A). Series: exact repeat runs, flat share,
a perfectly straight line (residual ~0). Text: TODO/TBD/lorem, "0 passed", "ran 0 tests", "skipped". Code (ast): stub
functions (pass / ... / NotImplementedError / return a constant), functions that return an argument untouched,
`assert True`-style constant asserts, and `except: pass` blocks that swallow failure.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, mean, numeric_columns, report, run_cli, slope, view  # noqa: E402

NAME = "trompe-l-oeil"
PLACE_NUM = {-1.0, 42.0, 999.0, 9999.0, 1234.0, 12345.0, 123.0, -999.0, 1e9, 99999.0}
PLACE_STR = re.compile(r"\b(?:TODO|TBD|FIXME|XXX+|lorem ipsum|placeholder|dummy|N/A|example\.com|foo|bar)\b", re.I)
FAKE_PASS = re.compile(r"\b(?:0 passed|ran 0 tests|0 tests?|no tests ran|collected 0 items|\d+ skipped)\b", re.I)


def _items(items):
    f, cols = [], numeric_columns(items)
    for c in cols:
        vals = [it[c] for it in items]
        if len(set(vals)) == 1:
            f.append({"what": f"column '{c}' is constant {vals[0]:g} in all {len(vals)} rows", "type": "constant"})
        ph = [v for v in vals if v in PLACE_NUM]
        if ph:
            f.append({"what": f"column '{c}' holds placeholder-looking value(s) {sorted(set(ph))}", "type": "placeholder"})
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            va, vb = [it[a] for it in items], [it[b] for it in items]
            if len(set(va)) > 1 and (va == vb or abs(corr(va, vb)) > 0.999999):
                f.append({"what": f"column '{b}' echoes '{a}' ({'identical' if va == vb else 'exact linear copy'})", "type": "echo"})
    for i, it in enumerate(items):
        for k, v in it.items():
            if isinstance(v, str) and PLACE_STR.search(v):
                f.append({"what": f"row {i} field '{k}' = {v!r} is a placeholder", "type": "placeholder"})
    return f


def _series(x):
    if len(x) < 4:
        raise ValueError("trompe-l-oeil needs 4+ points")
    d, f = diff(x), []
    run = best = 1
    for a, b in zip(x, x[1:]):
        run = run + 1 if a == b else 1
        best = max(best, run)
    if best >= 3:
        f.append({"what": f"longest exact-repeat run: {best} identical values (a stuck feed looks calm)", "type": "stuck"})
    b = slope(x)
    resid = [v - (mean(x) + b * (i - (len(x) - 1) / 2)) for i, v in enumerate(x)]
    if max(abs(r) for r in resid) <= 1e-9 * max(1.0, max(abs(v) for v in x)) and b != 0:
        f.append({"what": f"perfectly straight line (slope {b:+.4g}, zero residual): synthetic or interpolated", "type": "too-smooth"})
    flat = sum(v == 0 for v in d) / len(d)
    if flat >= 0.5:
        f.append({"what": f"{flat:.0%} of steps are exactly zero", "type": "stuck"})
    return f


def _code(src):
    f, tree = [], ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = [s for s in n.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str))]
            args = {a.arg for a in n.args.args}
            if len(body) == 1:
                s = body[0]
                if isinstance(s, ast.Pass) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and s.value.value is Ellipsis):
                    f.append({"what": f"def {n.name} (line {n.lineno}) is an empty stub", "type": "stub"})
                elif isinstance(s, ast.Raise) and "NotImplemented" in ast.dump(s):
                    f.append({"what": f"def {n.name} (line {n.lineno}) only raises NotImplementedError", "type": "stub"})
                elif isinstance(s, ast.Return) and isinstance(s.value, ast.Constant):
                    f.append({"what": f"def {n.name} (line {n.lineno}) always returns the constant {s.value.value!r}", "type": "constant"})
                elif isinstance(s, ast.Return) and isinstance(s.value, ast.Name) and s.value.id in args:
                    f.append({"what": f"def {n.name} (line {n.lineno}) returns its input '{s.value.id}' untouched", "type": "echo"})
        if isinstance(n, ast.Assert) and isinstance(n.test, ast.Constant) and n.test.value:
            f.append({"what": f"line {n.lineno}: assert on a constant {n.test.value!r} can never fail", "type": "vacuous"})
        if isinstance(n, ast.ExceptHandler) and all(isinstance(s, ast.Pass) for s in n.body):
            f.append({"what": f"line {n.lineno}: except block swallows the failure with pass", "type": "swallow"})
    return f


def apply(subject, kind=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k in ("items", "table"):
        if len(v) < 2:
            raise ValueError("trompe-l-oeil needs 2+ rows")
        f = _items(v)
    elif k == "series":
        f = _series(v)
    elif k == "code":
        f = _code(v)
    elif k in ("text", "plan"):
        text = v if k == "text" else "\n".join(v)
        f = [{"what": f"line {i}: {m.group()!r} in '{ln.strip()[:80]}'", "type": "placeholder" if PLACE_STR.search(ln) else "fake-pass"}
             for i, ln in enumerate(text.splitlines(), 1) for m in [PLACE_STR.search(ln) or FAKE_PASS.search(ln)] if m]
    else:
        raise ValueError(f"trompe-l-oeil cannot read {k}")
    types = sorted({x["type"] for x in f})
    summ = f"{len(f)} painted-on success mark(s): {', '.join(types)}" if f else "no painted-on success found (absence is not proof)"
    return view(NAME, k, f, summ, marks=len(f), types=types)


def _selftest() -> bool:
    ok = {}
    ok["probe items and probe code are clean (real outputs, no stubs)"] = apply(PROBES["items"])["stats"]["marks"] == 0 and apply(PROBES["code"])["stats"]["marks"] == 0
    rows = [{"name": "a", "x": 1.0, "y": 2.0, "score": 0.9, "note": "ok"}, {"name": "b", "x": 2.0, "y": 4.0, "score": 0.9, "note": "TODO"},
            {"name": "c", "x": 3.0, "y": 6.0, "score": 0.9, "note": "ok"}]
    t = apply(rows)
    ok["planted table: constant score, y echoes x, TODO note all found"] = set(t["stats"]["types"]) == {"constant", "echo", "placeholder"}
    stub = "def fit(x):\n    return x\n\ndef score(r):\n    return 1.0\n\ndef todo():\n    ...\n\ntry:\n    fit(1)\nexcept Exception:\n    pass\nassert True\n"
    c = apply(stub, kind="code")
    ok["planted code: echo, constant, stub, swallow and vacuous assert all found"] = set(c["stats"]["types"]) == {"echo", "constant", "stub", "swallow", "vacuous"}
    ok["planted series: stuck feed and a perfectly straight line"] = (
        "stuck" in apply([1.0, 2, 2, 2, 2, 3])["stats"]["types"] and "too-smooth" in apply([float(i) * 0.5 for i in range(20)])["stats"]["types"])
    ok["planted text: 'ran 0 tests' is a fake pass; probe text is clean"] = (
        apply("All green. Ran 0 tests in 0.01s. OK")["stats"]["types"] == ["fake-pass"] and apply(PROBES["text"])["stats"]["marks"] == 0)
    try:
        apply([{"name": "only"}])
        ok["planted bad input (a one-row table) is refused"] = False
    except ValueError:
        ok["planted bad input (a one-row table) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
