"""semfp - semantic fingerprints: a cache key that changes only when code an entry point USES changes.

Hashing a whole source file (tv-screener's fast cache, 2026-10-16: `_code_fp` hashes all of prims.py) throws away
every saved state on any edit - a comment, a docstring, an unrelated function. semfp hashes each top-level symbol of
a module by its AST (comments, whitespace, docstrings, line numbers and type-comment noise gone), builds the
reference graph between top-level symbols, and fingerprints an entry point as the hash of the CLOSURE of symbols it
reaches: its own body, the helpers and constants it names, transitively, and the imports they use.

Honest limits, reported as warnings: names reached dynamically (getattr, globals(), eval/exec, importlib) are not
followed - a fingerprint for code that uses them says DYNAMIC; symbols from OTHER modules are keyed by the import
statement only (fingerprint those modules too, or add a version constant).

    python semfp.py prims.py --entry Window,rolling_max          # fingerprint + closure
    python semfp.py --diff old_prims.py new_prims.py --entry Window   # which symbols changed; does the entry key move?
    from semfp import symbol_hashes, closure, fingerprint, diff
    python semfp.py --selftest
Exit: 0 ok (diff: entry fingerprints unchanged), 1 diff changed an entry fingerprint, 2 bad input.
"""
from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path

DYNAMIC = {"getattr", "globals", "locals", "eval", "exec", "vars", "__import__", "import_module"}


def _strip_doc(body):
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        return body[1:]
    return body


class _NoDoc(ast.NodeTransformer):
    def generic_visit(self, node):
        super().generic_visit(node)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            node.body = _strip_doc(node.body) or [ast.Pass()]
        return node


def _names_bound(node) -> list:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return [(a.asname or a.name).split(".")[0] for a in node.names]
    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        out = []
        for t in targets:
            out += [n.id for n in ast.walk(t) if isinstance(n, ast.Name)]
        return out
    return []


def symbols(source: str) -> dict:
    """{name: {"hash", "refs", "dynamic"}} for every top-level binding (functions, classes, imports, assignments).
    A name bound several times gets the hash of all its bindings in order."""
    tree = _NoDoc().visit(ast.parse(source))
    out = {}
    for node in tree.body:
        names = _names_bound(node)
        if not names:
            continue
        dump = ast.dump(node, annotate_fields=True, include_attributes=False)
        used = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
        used |= {n.value.id for n in ast.walk(node) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
        dyn = sorted(u for u in used if u in DYNAMIC) + sorted(
            n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute) and n.attr in DYNAMIC)
        for name in names:
            s = out.setdefault(name, {"dumps": [], "refs": set(), "dynamic": []})
            s["dumps"].append(dump)
            s["refs"] |= used - {name}
            s["dynamic"] = sorted(set(s["dynamic"]) | set(dyn))
    for name, s in out.items():
        s["hash"] = hashlib.sha256("\n".join(s.pop("dumps")).encode("utf-8")).hexdigest()
        s["refs"] = sorted(r for r in s["refs"] if r in out)
    return out


def symbol_hashes(source: str) -> dict:
    return {k: v["hash"] for k, v in symbols(source).items()}


def closure(syms: dict, entries) -> list:
    missing = [e for e in entries if e not in syms]
    if missing:
        raise ValueError(f"entry not defined at top level: {missing}")
    seen, stack = set(), list(entries)
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        stack.extend(syms[n]["refs"])
    return sorted(seen)


def fingerprint(source: str, entries) -> dict:
    syms = symbols(source)
    cl = closure(syms, entries)
    fp = hashlib.sha256("\n".join(f"{n}:{syms[n]['hash']}" for n in cl).encode("utf-8")).hexdigest()
    dyn = sorted({d for n in cl for d in syms[n]["dynamic"]})
    return {"fingerprint": fp[:16], "full": fp, "closure": cl, "dynamic": dyn}


def diff(old_src: str, new_src: str, entries=()) -> dict:
    a, b = symbol_hashes(old_src), symbol_hashes(new_src)
    res = {"changed": sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
           "added": sorted(b.keys() - a.keys()), "removed": sorted(a.keys() - b.keys()), "entries": {}}
    for e in entries:
        try:
            fa = fingerprint(old_src, [e])
        except ValueError:
            fa = None
        try:
            fb = fingerprint(new_src, [e])
        except ValueError:
            fb = None
        res["entries"][e] = {"old": fa and fa["fingerprint"], "new": fb and fb["fingerprint"],
                             "moved": (fa and fa["full"]) != (fb and fb["full"]),
                             "because": sorted(set(res["changed"] + res["added"] + res["removed"])
                                               & set((fa or {}).get("closure", []) + (fb or {}).get("closure", [])))}
    return res


# ---------------------------------------------------------------- selftest
BASE = '''"""module doc"""
import math

SCALE = 2.0
UNUSED_K = 7


def helper(x):
    """helper doc"""
    return math.sqrt(x) * SCALE


def entry(xs):
    return [helper(x) for x in xs]


def other(y):
    return y + UNUSED_K


class Win:
    def push(self, v):
        return helper(v)


def sneaky(name):
    return globals()[name](1)
'''


def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    f0 = fingerprint(BASE, ["entry"])
    check("closure follows helper, constant and import",
          f0["closure"] == ["SCALE", "entry", "helper", "math"])
    cosmetic = BASE.replace('"""helper doc"""', '"""a different doc"""').replace(
        "    return [helper(x) for x in xs]", "    # comment\n    return [helper( x )  for x in xs]")
    check("docstring, comment and whitespace edits keep the fingerprint", fingerprint(cosmetic, ["entry"]) == f0)
    unrelated = BASE.replace("return y + UNUSED_K", "return y - UNUSED_K").replace("UNUSED_K = 7", "UNUSED_K = 8")
    check("edits to unused code keep the fingerprint", fingerprint(unrelated, ["entry"])["full"] == f0["full"])
    used = BASE.replace("SCALE = 2.0", "SCALE = 2.5")
    check("a changed constant the entry uses moves it", fingerprint(used, ["entry"])["full"] != f0["full"])
    deep = BASE.replace("math.sqrt(x)", "math.fabs(x)")
    d = diff(BASE, deep, ["entry", "other", "Win"])
    check("diff names the changed helper and the entries it moves",
          d["changed"] == ["helper"] and d["entries"]["entry"]["moved"] and d["entries"]["Win"]["moved"]
          and not d["entries"]["other"]["moved"] and d["entries"]["entry"]["because"] == ["helper"])
    check("dynamic lookups are reported, not silently trusted",
          fingerprint(BASE, ["sneaky"])["dynamic"] == ["globals"] and fingerprint(BASE, ["entry"])["dynamic"] == [])
    check("an import change moves entries that use it",
          fingerprint(BASE.replace("import math", "import cmath as math"), ["entry"])["full"] != f0["full"])
    try:
        fingerprint(BASE, ["nope"])
        check("unknown entry refused", False)
    except ValueError:
        check("unknown entry refused", True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    args = list(argv)
    entries = []
    if "--entry" in args:
        i = args.index("--entry")
        entries = [e for e in args[i + 1].split(",") if e]
        del args[i:i + 2]
    try:
        if args[0] == "--diff":
            old, new = (Path(p).read_text(encoding="utf-8") for p in args[1:3])
            d = diff(old, new, entries)
            print(f"changed: {', '.join(d['changed']) or '-'}\nadded: {', '.join(d['added']) or '-'}\n"
                  f"removed: {', '.join(d['removed']) or '-'}")
            for e, r in d["entries"].items():
                print(f"entry {e}: {'MOVED' if r['moved'] else 'SAME'} {r['old']} -> {r['new']}"
                      + (f"  because {', '.join(r['because'])}" if r["because"] else ""))
            return 1 if any(r["moved"] for r in d["entries"].values()) else 0
        src = Path(args[0]).read_text(encoding="utf-8")
        if not entries:
            for k, v in sorted(symbol_hashes(src).items()):
                print(f"{v[:16]}  {k}")
            return 0
        r = fingerprint(src, entries)
    except (ValueError, OSError, IndexError, SyntaxError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"fingerprint {r['fingerprint']}  over {len(r['closure'])} symbols: {', '.join(r['closure'])}")
    if r["dynamic"]:
        print(f"WARNING DYNAMIC: closure uses {', '.join(r['dynamic'])} - names reached that way are not covered")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
