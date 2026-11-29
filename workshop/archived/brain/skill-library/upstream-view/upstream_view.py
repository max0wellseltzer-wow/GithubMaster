"""upstream_view - stand at one function (or plan step) and look upstream: everything that feeds it, level by level,
back to depth N - the functions it calls, its parameters and defaults, the literals and outside calls it reads; for a
plan, the earlier steps whose nouns it consumes (backs the upstream-view skill).

    python upstream_view.py <file.py|plan> [--opt target=NAME|STEP_NO] [--opt depth=3] [--json]
    python upstream_view.py --selftest
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view, words  # noqa: E402

KINDS = {"code", "plan"}
VAGUE = {"result", "results", "output", "it", "change", "this", "that", "answer", "outcome"}


def _is_code(text: str) -> bool:
    """Literal python text (not a .py path) - load_subject reads it as text."""
    try:
        return "def " in text and any(isinstance(n, ast.FunctionDef) for n in ast.walk(ast.parse(text)))
    except SyntaxError:
        return False


def feeds_code(src: str) -> dict:
    """{func: {"calls": local callees, "ext": outside calls, "args": params(+defaults), "lits": literals}}."""
    tree = ast.parse(src)
    defs = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    out = {}
    for name, node in defs.items():
        calls, ext, lits = set(), set(), set()
        for n in ast.walk(node):
            if isinstance(n, ast.Call):
                f = n.func
                nm = f.id if isinstance(f, ast.Name) else ("." + f.attr if isinstance(f, ast.Attribute) else None)
                if nm in defs:
                    calls.add(nm)
                elif nm:
                    ext.add(nm)
            elif isinstance(n, ast.Constant) and not isinstance(n.value, bool) and n.value not in (0, 1, None, ""):
                lits.add(repr(n.value))
        a = node.args
        dflt = dict(zip([x.arg for x in a.args][len(a.args) - len(a.defaults):], a.defaults))
        args = [x.arg + (f"={ast.unparse(dflt[x.arg])}" if x.arg in dflt else "") for x in a.args]
        out[name] = {"calls": sorted(calls), "ext": sorted(ext), "args": args, "lits": sorted(lits)}
    return out


def feeds_plan(steps: list) -> dict:
    nouns = [{w for w in words(s)[1:] if w not in STOP and len(w) > 2} for s in steps]
    out = {}
    for i, s in enumerate(steps):
        src = {j for j in range(i) if nouns[j] & (nouns[i] - VAGUE)}
        if nouns[i] & VAGUE and i > 0:
            src.add(i - 1)
        out[str(i + 1)] = {"calls": sorted(str(j + 1) for j in src), "ext": [], "args": [],
                           "lits": sorted(nouns[i] - VAGUE)}
    return out


def walk(graph: dict, target: str, depth: int) -> list:
    """BFS upstream: [(level, node)] without revisits."""
    seen, frontier, out = {target}, [target], []
    for lvl in range(1, depth + 1):
        nxt = []
        for n in frontier:
            for c in graph[n]["calls"]:
                if c not in seen:
                    seen.add(c)
                    nxt.append(c)
                    out.append((lvl, c))
        frontier = nxt
    return out


def apply(subject, kind=None, target=None, depth=3, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind == "text" and _is_code(value):
        kind = "code"
    if kind not in KINDS:
        raise ValueError(f"upstream-view reads python code or a plan, not {kind}")
    if not value:
        raise ValueError("empty subject")
    g = feeds_code(value) if kind == "code" else feeds_plan(value)
    if not g:
        raise ValueError("no functions or steps to stand on")
    depth = int(depth)
    if target is None:     # default: the node with the deepest upstream
        target = max(g, key=lambda n: (len(walk(g, n, depth)), -list(g).index(n)))
    target = str(target).split(".")[0] if kind == "plan" else str(target)
    if target not in g:
        raise ValueError(f"target {target!r} not found; have {sorted(g)}")
    label = (lambda n: f"step {n}: {value[int(n) - 1]}") if kind == "plan" else (lambda n: f"{n}()")
    feed = ((lambda n: f"nouns {g[n]['lits']}") if kind == "plan" else
            (lambda n: f"params {g[n]['args']} literals {g[n]['lits']} outside calls {g[n]['ext']}"))
    findings = [{"what": f"L0 {label(target)} reads {feed(target)}", "level": 0, "node": target}]
    up = walk(g, target, depth)
    for lvl, n in up:
        findings.append({"what": f"L{lvl} {label(n)} <- {feed(n)}", "level": lvl, "node": n, **g[n]})
    roots = [n for _, n in up if not g[n]["calls"]]
    ext = sorted({e for _, n in up for e in g[n]["ext"]} | set(g[target]["ext"]))
    summary = (f"{label(target)} is fed by {len(up)} upstream node(s) to depth {depth}; source nodes "
               f"{roots or 'none'}; outside inputs {ext or 'none'}")
    return view("upstream-view", kind, findings, summary, target=target, upstream=len(up), sources=roots,
                outside_inputs=ext)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["code"])
    ok["probe code: default target is main, fed by load and score"] = (
        v["stats"]["target"] == "main" and {f["node"] for f in v["findings"][1:]} == {"load", "score"})
    ok["probe code: outside inputs include open, .read and print"] = {"open", ".read", "print"} <= set(
        v["stats"]["outside_inputs"])
    sc = [f for f in v["findings"] if f["node"] == "score"][0]
    ok["probe code: score's default k=42 and constant 3.7 surface upstream"] = "k=42" in sc["args"] and "3.7" in sc["lits"]
    p = apply(PROBES["plan"], target=6)
    ok["probe plan: 'tell Max the result' is fed by step 5 then step 4"] = [f["node"] for f in p["findings"][1:3]] == ["5", "4"]
    deep = "def a():\n    return b()\n\ndef b():\n    return c()\n\ndef c():\n    return d()\n\ndef d():\n    return 1\n"
    ok["planted chain a<-b<-c<-d is cut at depth 2"] = [n for _, n in walk(feeds_code(deep), "a", 2)] == ["b", "c"]
    cyc = "def a():\n    return b()\n\ndef b():\n    return a()\n"
    ok["planted cycle a<->b terminates"] = [n for _, n in walk(feeds_code(cyc), "a", 5)] == ["b"]
    refused = []
    for bad, kw in ((PROBES["series"], {}), (PROBES["code"], {"target": "nope"})):
        try:
            apply(bad, **kw)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (a series, an unknown target) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("upstream-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
