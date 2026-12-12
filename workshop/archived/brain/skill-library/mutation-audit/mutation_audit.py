"""mutation_audit - who tests the tests? Plant small bugs in a skill's tool, in memory, and see if its own selftest
notices (backs the mutation-audit skill; plant-the-bug applied to skill-health).

For one tool file: parse it, enumerate mutation sites OUTSIDE the selftest code (comparisons flipped, + <-> -, * <-> /,
numeric constants nudged, and <-> or), pick up to `sample` of them (seeded), and for each one run the tool's
`--selftest` in a fresh subprocess on the MUTATED source - compiled under the original file path so the tool's own
sibling-import logic (Path(__file__).parents[...]) still works. The file on disk is never modified.

    killed   - the selftest failed: it can see this bug
    survived - the selftest still passed: a blind spot (or an equivalent mutant - judge it, see plant-the-bug)
    timeout  - the mutant hung (usually a loop bound broken): counted separately, not as a kill

    python mutation_audit.py <tool.py> [--sample 20] [--timeout 60]
    python mutation_audit.py --skills a,b,c [--sample 12]     # each skill's tools under ~/.claude/skills
    python mutation_audit.py --selftest
"""
from __future__ import annotations

import ast
import random
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_FUNCS = {"_selftest", "selftest", "main"}
SWAP_CMP = {ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
SWAP_BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}

LOADER = r"""
import ast, sys
sys.dont_write_bytecode = True
path, idx = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, __import__('os').path.dirname(path))
sys.path.insert(0, %r)
from mutation_audit import mutate_source
src = mutate_source(open(path, encoding='utf-8').read(), idx)
sys.argv = [path, '--selftest']
g = {'__name__': '__main__', '__file__': path}
exec(compile(src, path, 'exec'), g)
"""


def _protected(tree):
    """Line ranges of selftest/main functions: mutating the test itself proves nothing."""
    spans = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in SKIP_FUNCS:
            spans.append((node.lineno, node.end_lineno or node.lineno))
        # the `if __name__ == "__main__":` entry point: flipping it skips the selftest entirely and exits 0,
        # which would read as a "survivor" - a harness artifact, not a blind spot
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__"):
            spans.append((node.lineno, node.end_lineno or node.lineno))
    return spans


def sites(src: str):
    """Every mutation site as (index, line, description), in a stable order."""
    tree = ast.parse(src)
    spans = _protected(tree)
    inside = lambda n: any(a <= n.lineno <= b for a, b in spans)
    out = []
    for node in ast.walk(tree):
        if not hasattr(node, "lineno") or inside(node):
            continue
        if isinstance(node, ast.Compare):
            for j, op in enumerate(node.ops):
                if type(op) in SWAP_CMP:
                    out.append((node.lineno, f"{type(op).__name__} -> {SWAP_CMP[type(op)].__name__}", ("cmp", j)))
        elif isinstance(node, ast.BinOp) and type(node.op) in SWAP_BIN:
            out.append((node.lineno, f"{type(node.op).__name__} -> {SWAP_BIN[type(node.op)].__name__}", ("bin",)))
        elif isinstance(node, ast.BoolOp):
            out.append((node.lineno, f"{type(node.op).__name__} -> {'Or' if isinstance(node.op, ast.And) else 'And'}", ("bool",)))
        elif (isinstance(node, ast.Constant) and type(node.value) in (int, float) and not isinstance(node.value, bool)):
            out.append((node.lineno, f"{node.value!r} -> {node.value + 1!r}", ("const",)))
    return [(i, ln, d) for i, (ln, d, _) in enumerate(out)]


def mutate_source(src: str, idx: int) -> str:
    """Apply exactly the idx-th mutation from sites() and return the new source."""
    tree = ast.parse(src)
    spans = _protected(tree)
    inside = lambda n: any(a <= n.lineno <= b for a, b in spans)
    k = 0
    for node in ast.walk(tree):
        if not hasattr(node, "lineno") or inside(node):
            continue
        if isinstance(node, ast.Compare):
            for j, op in enumerate(node.ops):
                if type(op) in SWAP_CMP:
                    if k == idx:
                        node.ops[j] = SWAP_CMP[type(op)]()
                        return ast.unparse(tree)
                    k += 1
        elif isinstance(node, ast.BinOp) and type(node.op) in SWAP_BIN:
            if k == idx:
                node.op = SWAP_BIN[type(node.op)]()
                return ast.unparse(tree)
            k += 1
        elif isinstance(node, ast.BoolOp):
            if k == idx:
                node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
                return ast.unparse(tree)
            k += 1
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float) and not isinstance(node.value, bool):
            if k == idx:
                node.value = node.value + 1
                return ast.unparse(tree)
            k += 1
    raise IndexError(f"no mutation site {idx}")


def audit(tool: Path, sample: int = 20, timeout: int = 60, seed: str = "mutation_audit") -> dict:
    tool = Path(tool).resolve()
    src = tool.read_text(encoding="utf-8")
    if "--selftest" not in src:
        raise ValueError(f"{tool.name} has no --selftest to judge")
    all_sites = sites(src)
    picked = sorted(random.Random(f"{seed}/{tool.name}").sample(all_sites, min(sample, len(all_sites))))
    loader = LOADER % str(Path(__file__).resolve().parent)
    rows, cwd = [], tempfile.mkdtemp(prefix="mutaudit_")
    try:
        for idx, line, desc in picked:
            try:
                r = subprocess.run([sys.executable, "-B", "-c", loader, str(tool), str(idx)], cwd=cwd,
                                   capture_output=True, text=True, timeout=timeout)
                verdict = "survived" if r.returncode == 0 else "killed"
            except subprocess.TimeoutExpired:
                verdict = "timeout"
            rows.append({"site": idx, "line": line, "mutation": desc, "verdict": verdict})
    finally:
        import shutil
        shutil.rmtree(cwd, ignore_errors=True)
    k = sum(r["verdict"] == "killed" for r in rows)
    s = sum(r["verdict"] == "survived" for r in rows)
    return {"tool": tool.name, "sites": len(all_sites), "tried": len(rows), "killed": k, "survived": s,
            "timeout": len(rows) - k - s, "kill_rate": k / (k + s) if k + s else None, "rows": rows}


def _print(rep):
    kr = "n/a" if rep["kill_rate"] is None else f"{rep['kill_rate']:.0%}"
    print(f"{rep['tool']}: {rep['killed']}/{rep['killed'] + rep['survived']} mutants killed ({kr}), "
          f"{rep['timeout']} timeout, {rep['sites']} sites in all")
    for r in rep["rows"]:
        if r["verdict"] != "killed":
            print(f"   {r['verdict'].upper():<8} line {r['line']:>4}: {r['mutation']}")


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="mutaudit_selftest_"))
    try:
        strong = d / "strong.py"
        strong.write_text(
            "import sys\n"
            "def clamp(x, lo, hi):\n    return lo if x < lo else hi if x > hi else x\n"
            "def _selftest():\n"
            "    ok = clamp(-1, 0, 10) == 0 and clamp(11, 0, 10) == 10 and clamp(5, 0, 10) == 5\n"
            "    ok = ok and clamp(0, 0, 10) == 0 and clamp(10, 0, 10) == 10\n"
            "    print('PASS' if ok else 'FAIL'); return ok\n"
            "def main(a):\n    return 0 if _selftest() else 1\n"
            "if __name__ == '__main__':\n    sys.exit(main(sys.argv[1:]))  # --selftest\n", encoding="utf-8")
        weak = d / "weak.py"
        weak.write_text(strong.read_text(encoding="utf-8").replace(
            "    ok = clamp(-1, 0, 10) == 0 and clamp(11, 0, 10) == 10 and clamp(5, 0, 10) == 5\n"
            "    ok = ok and clamp(0, 0, 10) == 0 and clamp(10, 0, 10) == 10\n",
            "    ok = clamp(-1, 0, 10) == 0\n"), encoding="utf-8")       # never exercises the upper bound
        s_sites = sites(strong.read_text(encoding="utf-8"))
        ok["mutation sites are found, and none inside _selftest/main"] = (len(s_sites) == 2 and
                                                                         all(ln == 3 for _, ln, _ in s_sites))
        m0 = mutate_source(strong.read_text(encoding="utf-8"), 0)
        ok["a mutant differs from the original by exactly one operator"] = (">=" in m0 or "<=" in m0) and "clamp" in m0
        rs, rw = audit(strong, sample=10, timeout=30), audit(weak, sample=10, timeout=30)
        ok["a strong selftest kills every mutant"] = rs["kill_rate"] == 1.0
        ok["planted weak selftest lets mutants survive (blind spot found)"] = rw["survived"] >= 1
        ok["the file on disk is never modified"] = "x < lo" in strong.read_text(encoding="utf-8")
        try:
            mutate_source("x = 1\n", 5)
            ok["planted bad input (no such site) is rejected"] = False
        except IndexError:
            ok["planted bad input (no such site) is rejected"] = True
        nosel = d / "nosel.py"
        nosel.write_text("x = 1 + 2\n", encoding="utf-8")
        try:
            audit(nosel)
            ok["a tool without --selftest is refused"] = False
        except ValueError:
            ok["a tool without --selftest is refused"] = True
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    sample = int(argv[argv.index("--sample") + 1]) if "--sample" in argv else 20
    timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 60
    if "--skills" in argv:
        root = Path(__file__).resolve().parents[1]
        tools = []
        for name in argv[argv.index("--skills") + 1].split(","):
            tools += [p for p in sorted((root / name).rglob("*.py")) if "__pycache__" not in p.parts
                      and not p.name.startswith("test_") and "evals" not in p.parts
                      and "--selftest" in p.read_text(encoding="utf-8", errors="replace")]
    else:
        tools = [Path(argv[0])]
    for t in tools:
        _print(audit(t, sample, timeout))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
