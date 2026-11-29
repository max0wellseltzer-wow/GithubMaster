"""convergence - find functions in DIFFERENT skills that independently evolved the same code
(backs the convergence-detector skill).

Convergent evolution: wings in birds, bats and insects; the eye, more than 40 times. Unrelated lineages reach the
same design because the problem demands it. In a skill library that is duplicated code with different names: two
tools each wrote their own `sharpe`, `_mean` or Nelder-Mead. Each function's AST is normalised - docstring,
annotations and its own name dropped, arguments and local variables renamed to positional placeholders in order
of first use, constants and outside names (math, sum, other functions) kept - then hashed (exact twins) and
shingled (near twins, Jaccard on 4-grams of the normalised token stream). Pairs at or above the threshold are
candidates for a shared module, the way matrix-lite and nelder-mead were split out.

    python convergence.py --threshold 0.7         # families + near twins in ~/.claude/skills (no args = selftest)
    python convergence.py --root DIR --threshold 0.6 --top 30
    python convergence.py --selftest
"""
from __future__ import annotations

import ast
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "exaptation-finder"))
from exaptation import DEFAULT_ROOT, index_functions  # noqa: E402

SKIP_NAMES = {"main", "_selftest", "_print"}
K = 4


class _Renamer(ast.NodeTransformer):
    """Args and locally bound names -> _v0, _v1 ... in order of first appearance; outside names untouched."""

    def __init__(self, bound: set):
        self.bound, self.map = bound, {}

    def _name(self, n):
        if n not in self.bound:
            return n
        if n not in self.map:
            self.map[n] = f"_v{len(self.map)}"
        return self.map[n]

    def visit_Name(self, node):
        node.id = self._name(node.id)
        return node

    def visit_arg(self, node):
        node.arg = self._name(node.arg)
        node.annotation = None
        return node


def _bound_names(fn) -> set:
    """Every name the function binds itself: parameters, assignment/for/with/except targets, comprehension
    variables, nested defs, imports inside the body."""
    out = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.arg):
            out.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            out.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node is not fn:
            out.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
    return out


def norm_tree(fn):
    """A normalised deep copy of a FunctionDef: own name -> _f, decorators, docstrings (also of nested defs) and
    annotations removed, parameters and locally bound names -> _v0, _v1 ... in order of first appearance."""
    f = ast.parse(ast.unparse(fn)).body[0]          # a fresh copy; ~5x faster than copy.deepcopy on big trees
    f.name, f.decorator_list = "_f", []
    for node in ast.walk(f):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                node.body = body[1:] or [ast.Pass()]
            if not isinstance(node, ast.ClassDef):
                node.returns = None
        elif isinstance(node, ast.AnnAssign):
            node.annotation = ast.Constant(None)
    return _Renamer(_bound_names(fn)).visit(f)


def normalise(fn) -> str:
    """Canonical text of a FunctionDef: two functions that differ only in names, docstrings, annotations or
    formatting get the same string; a changed constant or operator does not."""
    return ast.dump(norm_tree(fn), annotate_fields=False, include_attributes=False)


def body_hash(fn) -> str:
    """16-hex digest of the normal form - equal hashes mean the same code under different names."""
    return hashlib.sha1(normalise(fn).encode()).hexdigest()[:16]


def _stream(tree) -> list:
    out = []
    for node in ast.walk(tree):
        out.append(type(node).__name__)
        for attr in ("id", "arg", "attr"):
            v = getattr(node, attr, None)
            if isinstance(v, str):
                out.append(v)
        if isinstance(node, ast.Constant):
            out.append(repr(node.value)[:20])
        if isinstance(node, (ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.AugAssign)):
            out.append(type(node.op).__name__)
        if isinstance(node, ast.Compare):
            out.extend(type(o).__name__ for o in node.ops)
    return out


def shingles(fn, k: int = K) -> set:
    """k-grams of the normalised token stream (node types, kept names, constants, operators)."""
    s = _stream(norm_tree(fn))
    return {tuple(s[i:i + k]) for i in range(max(len(s) - k + 1, 1))}


def size(fn) -> int:
    """Statements in the body, docstring excluded (no copy made)."""
    n = sum(1 for x in ast.walk(fn) if isinstance(x, ast.stmt)) - 1
    b = fn.body
    has_doc = b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str)
    return n - (1 if has_doc else 0)


def fingerprint(fn, k: int = K) -> tuple:
    """(body_hash, shingles, size) from ONE normalisation - what convergent_pairs and skill-finder's salvage use."""
    t = norm_tree(fn)
    s = _stream(t)
    h = hashlib.sha1(ast.dump(t, annotate_fields=False, include_attributes=False).encode()).hexdigest()[:16]
    return h, {tuple(s[i:i + k]) for i in range(max(len(s) - k + 1, 1))}, size(fn)


def convergent_pairs(root=DEFAULT_ROOT, threshold: float = 0.7, min_statements: int = 4,
                     index: list | None = None) -> list:
    """Pairs of functions in different skills with shingle Jaccard >= threshold (exact = identical normal form),
    largest/most similar first. Functions under min_statements (one-liners, wrappers) are ignored."""
    idx = index if index is not None else index_functions(root, include_private=True, keep_ast=True)
    funcs = []
    for r in idx:
        fn = r["node"]
        if r["name"] in SKIP_NAMES or r["name"].startswith("test") or size(fn) < min_statements:
            continue
        h, sh, n = fingerprint(fn)
        funcs.append((r, sh, h, n))
    inv = {}
    for i, (_, sh, _, _) in enumerate(funcs):
        for s in sh:
            inv.setdefault(s, []).append(i)
    cap = max(20, len(funcs) // 20)                     # boilerplate shingles shared by everyone carry no signal
    overlap = {}
    for ids in inv.values():
        if len(ids) > cap:
            continue
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                overlap[(ids[a], ids[b])] = overlap.get((ids[a], ids[b]), 0) + 1
    out = []
    for (i, j), c in overlap.items():
        ri, si, hi, ni = funcs[i]
        rj, sj, hj, nj = funcs[j]
        if ri["skill"] == rj["skill"]:
            continue
        if c < threshold * min(len(si), len(sj)) * 0.5:
            continue
        sim = 1.0 if hi == hj else len(si & sj) / len(si | sj)
        if sim >= threshold:
            out.append({"sim": round(sim, 3), "exact": hi == hj, "statements": min(ni, nj),
                        "a": f"{ri['skill']}:{ri['module']}.{ri['name']}", "b": f"{rj['skill']}:{rj['module']}.{rj['name']}",
                        "a_lines": ri["lines"], "b_lines": rj["lines"]})
    out.sort(key=lambda p: (-p["sim"], -p["statements"], p["a"], p["b"]))
    return out


def families(pairs: list, min_sim: float = 0.9) -> list:
    """Group pairs at >= min_sim into families (union-find): one shared-module candidate each, biggest
    payoff (members x statements) first. Five copies of _rmtree are one finding, not ten pairs."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    stmts = {}
    for p in pairs:
        if p["sim"] >= min_sim:
            parent[find(p["a"])] = find(p["b"])
            for k in ("a", "b"):
                stmts[p[k]] = max(stmts.get(p[k], 0), p["statements"])
    groups = {}
    for m in stmts:
        groups.setdefault(find(m), []).append(m)
    fams = [{"members": sorted(g), "statements": max(stmts[m] for m in g),
             "skills": len({m.split(":")[0] for m in g})} for g in groups.values()]
    fams.sort(key=lambda f: (-f["skills"] * f["statements"], f["members"]))
    return fams


def _selftest() -> bool:
    ok = {}
    root = Path(tempfile.mkdtemp(prefix="converge_"))

    def put(rel, src):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src, encoding="utf-8")
    sharpe_a = ('import math\ndef sharpe(r):\n    """Annualised Sharpe."""\n    n = len(r)\n    m = sum(r) / n\n'
                '    v = sum((x - m) ** 2 for x in r) / (n - 1)\n    sd = math.sqrt(v)\n    if sd == 0:\n'
                '        return 0.0\n    return m / sd * math.sqrt(252)\n')
    sharpe_b = ('import math\ndef sharpe_ratio(returns: list) -> float:\n    count = len(returns)\n'
                '    mu = sum(returns) / count\n    var = sum((y - mu) ** 2 for y in returns) / (count - 1)\n'
                '    s = math.sqrt(var)\n    if s == 0:\n        return 0.0\n    return mu / s * math.sqrt(252)\n')
    sharpe_c = sharpe_a.replace("(n - 1)", "n").replace("252", "365")         # a different definition
    try:
        put("alpha/a.py", sharpe_a + "def tiny(x):\n    return x + 1\n")
        put("beta/b.py", sharpe_b + "def tiny2(y):\n    return y + 1\n")
        put("gamma/c.py", sharpe_c)
        put("zeta/z.py", sharpe_b.replace("sharpe_ratio", "sr"))                 # a third independent copy
        put("alpha/a2.py", sharpe_a.replace("def sharpe(", "def sharpe_copy("))   # same skill: not convergence
        put("delta/d.py", "def walk(graph, start):\n    seen = {start}\n    todo = [start]\n    while todo:\n"
            "        n = todo.pop()\n        for m in graph.get(n, []):\n            if m not in seen:\n"
            "                seen.add(m)\n                todo.append(m)\n    return seen\n")
        put("epsilon/bad.py", "def broken(:\n")                                     # planted bad input
        tree_a = ast.parse(sharpe_a).body[1]
        tree_b = ast.parse(sharpe_b).body[1]
        ok["renamed args/locals, docstring and annotations do not change the normal form"] = (
            normalise(tree_a) == normalise(tree_b))
        ok["a changed constant does change it"] = normalise(tree_a) != normalise(ast.parse(sharpe_c).body[1])
        ok["outside names (math.sqrt, sum, len) survive normalisation"] = (
            "sqrt" in normalise(tree_a) and "'sum'" in normalise(tree_a))
        pairs = convergent_pairs(root, threshold=0.5)
        keyed = {frozenset((p["a"], p["b"])): p for p in pairs}
        ab = keyed.get(frozenset(("alpha:a.sharpe", "beta:b.sharpe_ratio")))
        ok["the planted twins are found as an EXACT pair (sim 1.0)"] = bool(ab) and ab["exact"] and ab["sim"] == 1.0
        ac = keyed.get(frozenset(("alpha:a.sharpe", "gamma:c.sharpe")))
        ok["a near-twin with different constants scores high but not exact"] = (
            bool(ac) and not ac["exact"] and 0.5 <= ac["sim"] < 1.0)
        ok["copies inside the SAME skill are not reported"] = not any(
            p["a"].split(":")[0] == p["b"].split(":")[0] for p in pairs)
        ok["unrelated code (graph walk) pairs with nothing"] = not any("delta:" in p["a"] + p["b"] for p in pairs)
        ok["one-liners are below min size and ignored"] = not any("tiny" in p["a"] + p["b"] for p in pairs)
        ok["sorted most similar first"] = pairs == sorted(pairs, key=lambda p: (-p["sim"], -p["statements"], p["a"], p["b"]))
        fam = families(pairs)
        ok["three copies collapse into ONE family across three skills; the near-twin stays out"] = (
            len(fam) == 1 and fam[0]["skills"] == 3 and not any("gamma" in m for m in fam[0]["members"]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opts = {"--root": str(DEFAULT_ROOT), "--threshold": "0.7", "--top": "20", "--min": "4"}
    for i, a in enumerate(argv):
        if a in opts and i + 1 < len(argv):
            opts[a] = argv[i + 1]
    pairs = convergent_pairs(Path(opts["--root"]), float(opts["--threshold"]), int(opts["--min"]))
    print(f"{len(pairs)} cross-skill pairs at sim >= {opts['--threshold']} (exact twins: "
          f"{sum(p['exact'] for p in pairs)})")
    fams = families(pairs)
    print(f"families at sim >= 0.9 ({len(fams)}), biggest payoff first:")
    for f in fams[: int(opts["--top"])]:
        print(f"  {f['skills']} skills x {f['statements']} stmts: {', '.join(f['members'])}")
    print("near twins (0.9 > sim >= threshold):")
    for p in [p for p in pairs if p["sim"] < 0.9][: int(opts["--top"])]:
        print(f"  {p['sim']:.2f}  {p['statements']:3d} stmts  {p['a']}  <->  {p['b']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
