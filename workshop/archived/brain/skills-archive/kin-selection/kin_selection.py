"""kin-selection: rank Python modules for improvement effort by Hamilton's rule  r*B > C.

For every module i under ROOT (recursive, __pycache__/.venv skipped):
  B_i  = number of local modules that depend on i, directly or transitively (who benefits from a fix)
  r_ij = Jaccard relatedness of the "genes" two modules carry: the imported module names and the
         function/attribute names they call (a fix in one usually ports to its kin)
  C_i  = cost, lines of code / --cost-per (default 100 lines = 1 unit)
  inclusive benefit  W_i = B_i + sum over CLOSE kin (r_ij >= --r-min, default 0.25 = half-siblings) of r_ij * B_j
  label INVEST when W_i > C_i (Hamilton holds), else DEFER.

python kin_selection.py ROOT [--top 20] [--focus MODULE] [--json]
python kin_selection.py --selftest
"""
import argparse, ast, json, sys, tempfile
from pathlib import Path

SKIP = {"__pycache__", ".venv", "venv", ".git", "node_modules"}


def modules(root):
    root = Path(root)
    out = {}
    for p in sorted(root.rglob("*.py")):
        if set(p.relative_to(root).parts) & SKIP:
            continue
        name = ".".join(p.relative_to(root).with_suffix("").parts)
        if name.endswith(".__init__"):
            name = name[:-9]
        out[name] = p
    return out


def genes(path):
    """(imported module names, called names, line count)"""
    src = path.read_text(encoding="utf-8", errors="replace")
    lines = sum(1 for ln in src.splitlines() if ln.strip() and not ln.strip().startswith("#"))
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set(), set(), lines
    imps, calls = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imps |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            base = ("." * n.level) + (n.module or "")
            imps.add(base)
            imps |= {f"{base}.{a.name}" for a in n.names}
        elif isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                calls.add(f.id)
            elif isinstance(f, ast.Attribute):
                calls.add(f.attr)
    return imps, calls, lines


def resolve(imp, mods):
    """map an import string to local module names (by full name or last components)"""
    imp = imp.lstrip(".")
    hits = set()
    for m in mods:
        if imp == m or imp.endswith("." + m) or m.endswith("." + imp) or m.split(".")[-1] == imp.split(".")[-1] and imp:
            hits.add(m)
    return hits


def analyse(root, cost_per=100.0, r_min=0.25):
    mods = modules(root)
    g = {m: genes(p) for m, p in mods.items()}
    deps = {m: set() for m in mods}            # m imports deps[m]
    for m, (imps, _, _) in g.items():
        for i in imps:
            deps[m] |= resolve(i, mods) - {m}
    users = {m: set() for m in mods}
    for m, ds in deps.items():
        for d in ds:
            users[d].add(m)
    B = {}
    for m in mods:                              # transitive dependents
        seen, stack = set(), list(users[m])
        while stack:
            x = stack.pop()
            if x not in seen and x != m:
                seen.add(x)
                stack.extend(users[x])
        B[m] = len(seen)
    gs = {m: (g[m][0] | {"call:" + c for c in g[m][1]}) for m in mods}

    def r(a, b):
        u = gs[a] | gs[b]
        return len(gs[a] & gs[b]) / len(u) if u else 0.0

    rows = []
    for m in mods:
        kin = sorted(((round(r(m, o), 3), o) for o in mods if o != m), reverse=True)
        W = B[m] + sum(rv * B[o] for rv, o in kin if rv >= r_min)
        C = g[m][2] / cost_per
        rows.append({"module": m, "B": B[m], "W": round(W, 3), "C": round(C, 3), "net": round(W - C, 3),
                     "label": "INVEST" if W > C else "DEFER",
                     "kin": [(o, rv) for rv, o in kin[:3] if rv > 0]})
    rows.sort(key=lambda x: -x["net"])
    return rows


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "core.py").write_text("import json\ndef load(p):\n    return json.loads(p)\n", encoding="utf-8")
        for n in ("a", "b"):
            (d / f"{n}.py").write_text("import core\nimport csv\nx = core.load('1')\ny = csv.reader([])\n", encoding="utf-8")
        (d / "c.py").write_text("from a import x\nprint(x)\n", encoding="utf-8")
        (d / "lonely.py").write_text("\n".join(f"v{i} = {i}" for i in range(400)) + "\n", encoding="utf-8")
        (d / "broken.py").write_text("def (:\n", encoding="utf-8")
        rows = {x["module"]: x for x in analyse(d)}
        check("core has 3 transitive dependents (a, b, c)", rows["core"]["B"] == 3)
        check("a has one dependent (c)", rows["a"]["B"] == 1)
        check("a and b are close kin", rows["a"]["kin"] and rows["a"]["kin"][0][0] == "b" and rows["a"]["kin"][0][1] > 0.9)
        check("big isolated module is DEFER", rows["lonely"]["label"] == "DEFER" and rows["lonely"]["B"] == 0)
        check("core is INVEST and ranks first", analyse(d)[0]["module"] == "core" and rows["core"]["label"] == "INVEST")
        check("kin benefit: b inherits a's dependent via r", rows["b"]["W"] > rows["b"]["B"])
        check("syntax error does not crash", "broken" in rows)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--focus")
    ap.add_argument("--cost-per", type=float, default=100.0)
    ap.add_argument("--r-min", type=float, default=0.25)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.root:
        ap.error("ROOT is required")
    rows = analyse(a.root, a.cost_per, a.r_min)
    if a.focus:
        rows = [x for x in rows if x["module"] == a.focus]
    if a.json:
        print(json.dumps(rows[:a.top], indent=1))
        return 0
    print(f"{'module':<40} {'B':>4} {'W=B+sum rB':>11} {'C':>6} {'net':>7}  label   closest kin")
    for x in rows[:a.top]:
        kin = ", ".join(f"{o} r={rv}" for o, rv in x["kin"])
        print(f"{x['module']:<40} {x['B']:>4} {x['W']:>11} {x['C']:>6} {x['net']:>7}  {x['label']:<7} {kin}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
