"""downstream_view - stand at one function (or plan step) and look downstream: every caller or later step that
consumes it, transitively, how each call site uses what it returns (kept, passed on, returned, discarded), and the
blast radius as a share of the whole (backs the downstream-view skill).

    python downstream_view.py <file.py|plan> [--opt target=NAME|STEP_NO] [--json]
    python downstream_view.py --selftest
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
    try:
        return "def " in text and any(isinstance(n, ast.FunctionDef) for n in ast.walk(ast.parse(text)))
    except SyntaxError:
        return False


def consumers_code(src: str) -> tuple:
    """({callee: {caller: [use, ...]}}, [all function names]). use = how the call site treats the return value."""
    tree = ast.parse(src)
    defs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    names = [d.name for d in defs]
    used = {n: {} for n in names}
    for d in defs:
        parent = {c: p for p in ast.walk(d) for c in ast.iter_child_nodes(p)}
        loads = [n.id for n in ast.walk(d) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)]
        for n in ast.walk(d):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in used:
                p = parent.get(n)
                if isinstance(p, ast.Expr):
                    use = "discarded"
                elif isinstance(p, ast.Assign) and isinstance(p.targets[0], ast.Name):
                    var = p.targets[0].id
                    use = f"kept as '{var}'" + ("" if var in loads else " but never read (dead)")
                elif isinstance(p, ast.Return):
                    use = "returned onward"
                elif isinstance(p, ast.Call):
                    f = p.func
                    use = "passed into " + (f.id if isinstance(f, ast.Name) else getattr(f, "attr", "?"))
                else:
                    use = "used in an expression"
                used[n.func.id].setdefault(d.name, []).append(f"line {n.lineno}: {use}")
    return used, names


def consumers_plan(steps: list) -> tuple:
    nouns = [{w for w in words(s)[1:] if w not in STOP and len(w) > 2} for s in steps]
    used = {str(i + 1): {} for i in range(len(steps))}
    for j in range(len(steps)):
        for i in range(j):
            if nouns[i] & (nouns[j] - VAGUE):
                used[str(i + 1)][str(j + 1)] = [f"reuses {sorted(nouns[i] & nouns[j])}"]
            elif i == j - 1 and nouns[j] & VAGUE:
                used[str(i + 1)][str(j + 1)] = ["refers to its output ('the result'/'the change')"]
    return used, list(used)


def reach(used: dict, target: str) -> list:
    seen, frontier, out, lvl = {target}, [target], [], 0
    while frontier:
        lvl += 1
        nxt = []
        for n in frontier:
            for c in used.get(n, {}):
                if c not in seen:
                    seen.add(c)
                    nxt.append(c)
                    out.append((lvl, c, n))
        frontier = nxt
    return out


def apply(subject, kind=None, target=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind == "text" and _is_code(value):
        kind = "code"
    if kind not in KINDS:
        raise ValueError(f"downstream-view reads python code or a plan, not {kind}")
    if not value:
        raise ValueError("empty subject")
    used, names = consumers_code(value) if kind == "code" else consumers_plan(value)
    if not names:
        raise ValueError("no functions or steps to stand on")
    if target is None:     # default: the node with the widest downstream
        target = max(names, key=lambda n: (len(reach(used, n)), -names.index(n)))
    target = str(target).split(".")[0] if kind == "plan" else str(target)
    if target not in used:
        raise ValueError(f"target {target!r} not found; have {names}")
    label = (lambda n: f"step {n}: {value[int(n) - 1]}") if kind == "plan" else (lambda n: f"{n}()")
    down = reach(used, target)
    findings = []
    for lvl, n, via in down:
        for u in used[via][n]:
            findings.append({"what": f"D{lvl} {label(n)} consumes {label(via)} - {u}", "level": lvl, "node": n,
                             "via": via, "use": u})
    dead = [f for f in findings if "discarded" in f["use"] or "dead" in f["use"]]
    radius = len(down) / max(1, len(names) - 1)
    summary = (f"changing {label(target)} reaches {len(down)}/{len(names) - 1} other node(s) "
               f"(blast radius {radius:.0%}); {len(dead)} call site(s) throw its output away")
    if not down:
        summary += "; nothing downstream names its output - dead end or an implicit link"
    return view("downstream-view", kind, findings, summary, target=target, reached=len(down),
                blast_radius=round(radius, 3), wasted_uses=len(dead))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["code"])
    ok["probe code: load() is consumed by main() only (blast radius 50%)"] = (
        v["stats"]["target"] == "load" and v["stats"]["reached"] == 1 and v["stats"]["blast_radius"] == 0.5)
    ok["probe code: main keeps load()'s return as 'data' but never reads it"] = "never read" in v["findings"][0]["use"]
    s = apply(PROBES["code"], target="score")
    ok["probe code: score()'s return is passed into print"] = s["findings"][0]["use"].endswith("passed into print")
    chain = "def a():\n    return 1\n\ndef b():\n    return a()\n\ndef c():\n    b()\n\ndef d():\n    return c() + 1\n"
    t = apply(chain, target="a")
    ok["planted chain a->b->c->d: blast radius 100% at depths 1..3"] = (
        [f["level"] for f in t["findings"]] == [1, 2, 3] and t["stats"]["blast_radius"] == 1.0)
    ok["planted bare call b() is reported as discarded"] = any("discarded" in f["use"] for f in t["findings"])
    p = apply(PROBES["plan"], target=4)
    ok["probe plan: step 4 flows into step 5 then step 6"] = [f["node"] for f in p["findings"]] == ["5", "6"]
    refused = []
    for bad, kw in ((PROBES["items"], {}), (PROBES["code"], {"target": "nope"})):
        try:
            apply(bad, **kw)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (items, an unknown target) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("downstream-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
