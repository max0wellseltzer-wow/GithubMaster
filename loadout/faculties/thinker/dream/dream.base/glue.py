#!/usr/bin/env python3
"""Glue: flaws that live between parts of a program, where each part looks right alone.

    python3 glue.py edges ROOT PKG          the calls from one module of package PKG (a folder in ROOT) into another
    python3 glue.py card                    what a helper tags, and how
    python3 glue.py gaps TAGS.json...       what someone counts on that nobody ensures, and what two parts ensure in clashing ways
    python3 glue.py --selftest

Each helper sees ONE module and the edges that touch it, never the others, and tags every shared thing from a fixed list
as "ensure" (this module makes it true) or "count_on" (this module needs someone else to). Code then walks the tags:
A trusts B to sort, B trusts C, C trusts A, so nobody sorts, though every pair of modules reads as fine.
Standard library only. Exit 0 nothing found, 1 gaps or clashes, 2 cannot tell (no edges, unreadable input)."""
import ast, json, os, sys
from collections import defaultdict

PROPS = {
    "may_be_none": "the value can be None / missing / empty",
    "inside_root": "a path stays inside the workspace or project folder",
    "absolute_path": "a path is absolute (or relative to what)",
    "exists": "the file, folder or key exists before use",
    "valid_format": "the data parses (JSON, Python, a name pattern) and has the expected shape",
    "trusted": "the data comes from the user or the program, not from a file anyone could edit",
    "raises": "which errors can come out (value: the error names, or none)",
    "atomic": "a write is all or nothing; nobody sees it half done",
    "one_at_a_time": "no other process or thread touches it at the same moment",
    "cleaned_up": "who removes temp files, locks or state afterwards",
    "quoted": "a value put into a shell command, a path or code is quoted or escaped",
    "units": "units, encoding or time zone (value: which)",
    "order": "sorted, deduplicated, or in a given order",
}

CARD = """You see ONE module of a program and the list of calls between it and the others (EDGES). You do not see the other modules.
For every shared thing in those calls (an argument, a return value, a file or folder both sides touch, a setting, global state),
and for every property below that matters to it, write one tag:
  {"module": "<this module>", "thing": "<callee module>:<function>:<arg name | return | file:<name> | state:<name>>",
   "property": "<one of the list>", "stance": "ensure" | "count_on", "value": "<what exactly, short>", "line": <line in this module>}
"ensure" = code in THIS module makes it true (show the line). "count_on" = this module needs it true and does nothing to make it so.
Tag what the code does, not what it should do. Tag both sides when this module is both caller and callee. No flaws, no opinions.
Properties:
""" + "\n".join(f"  {k}: {v}" for k, v in PROPS.items())


def modules(root, pkg):
    base = os.path.join(root, pkg); out = {}
    for d, _, fs in os.walk(base):
        if "__pycache__" in d or "/test" in d: continue
        for f in fs:
            if f.endswith(".py"):
                p = os.path.join(d, f); name = os.path.relpath(p, root)[:-3].replace(os.sep, ".")
                out[name.removesuffix(".__init__")] = p
    return out


def edges(root, pkg):
    mods = modules(root, pkg); found = []
    for name, p in sorted(mods.items()):
        try: tree = ast.parse(open(p, encoding="utf-8").read())
        except (SyntaxError, UnicodeDecodeError): continue
        alias, direct = {}, {}
        here = name.rsplit(".", 1)[0] if not p.endswith("__init__.py") else name
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                src = n.module or ""
                if n.level: src = ".".join(here.split(".")[: len(here.split(".")) - n.level + 1] + ([src] if src else []))
                for a in n.names:
                    full = f"{src}.{a.name}"
                    if full in mods: alias[a.asname or a.name] = full
                    elif src in mods: direct[a.asname or a.name] = (src, a.name)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in mods: alias[a.asname or a.name.split(".")[-1]] = a.name
        for fn in [x for x in ast.walk(tree) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))] + [tree]:
            body = fn.body if fn is not tree else [x for x in tree.body if not isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
            for n in [m for b in body for m in ast.walk(b)]:
                if not isinstance(n, ast.Call): continue
                f = n.func
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in alias and alias[f.value.id] != name:
                    found.append((name, getattr(fn, "name", "<module>"), alias[f.value.id], f.attr, n.lineno))
                elif isinstance(f, ast.Name) and f.id in direct and direct[f.id][0] != name:
                    found.append((name, getattr(fn, "name", "<module>"), direct[f.id][0], direct[f.id][1], n.lineno))
    return sorted(set(found))


def gaps(tags):
    """A gap: a module counts on something that belongs to ANOTHER module (or a shared file), and no tag anywhere ensures it.
    Counting on your own function is not a gap between parts, so it is left out."""
    by = defaultdict(list)
    for t in tags:
        if t.get("property") not in PROPS or t.get("stance") not in ("ensure", "count_on") or not t.get("thing"): continue
        by[(t["thing"].strip(), t["property"])].append(t)
    tagged = {t.get("module") for t in tags}
    out = []
    for (thing, prop), ts in sorted(by.items()):
        owner = thing.split(":")[0]
        ens = [t for t in ts if t["stance"] == "ensure"]
        cnt = [t for t in ts if t["stance"] == "count_on" and t.get("module") != owner]
        if cnt and not ens and (owner in tagged or owner == "file"):
            out.append(("GAP", thing, prop, f"counted on by {', '.join(sorted({t['module'] for t in cnt}))}; nobody ensures it", cnt))
        vals = {str(t.get("value", "")).strip().lower() for t in ens if str(t.get("value", "")).strip()}
        if len(vals) > 1 and len({t.get("module") for t in ens}) > 1:
            out.append(("CLASH", thing, prop, "ensured in different ways by different modules: " + " / ".join(sorted(vals)), ens))
    return out


def main(a):
    if a[:1] == ["--selftest"]: return selftest()
    if a[:1] == ["card"]: print(CARD); return 0
    if a[:1] == ["edges"] and len(a) == 3:
        e = edges(a[1], a[2])
        if not e: print("CANNOT TELL: no calls between modules found"); return 2
        for c in e: print(f"{c[0]}.{c[1]} (line {c[4]}) -> {c[2]}.{c[3]}")
        return 0
    if a[:1] == ["gaps"] and len(a) > 1:
        try: tags = [t for p in a[1:] for t in json.load(open(p, encoding="utf-8"))]
        except (OSError, ValueError, TypeError) as e: print(f"CANNOT TELL: bad input ({e})"); return 2
        g = gaps(tags)
        for kind, thing, prop, why, ts in g:
            print(f"{kind} {thing} [{prop}]: {why}; lines " + ", ".join(f"{t['module']}:{t.get('line')}" for t in ts))
        print(f"{len(g)} to check by running" if g else "no gaps or clashes in these tags"); return 1 if g else 0
    print(__doc__); return 2


def selftest():
    import tempfile, contextlib, io
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "p"))
    open(os.path.join(d, "p", "__init__.py"), "w").close()
    open(os.path.join(d, "p", "a.py"), "w").write("from . import b\nfrom .c import sort_it\ndef go(x):\n    return b.use(x) + sort_it(x)\n")
    open(os.path.join(d, "p", "b.py"), "w").write("def use(x):\n    return x[0]\n")
    open(os.path.join(d, "p", "c.py"), "w").write("def sort_it(x):\n    return x\n")
    e = edges(d, "p"); q = [("edges between modules", ("p.a", "go", "p.b", "use", 4) in e and ("p.a", "go", "p.c", "sort_it", 4) in e)]
    T = [{"module": "p.a", "thing": "p.b:use:x", "property": "order", "stance": "count_on", "value": "sorted", "line": 4},
         {"module": "p.b", "thing": "p.b:use:x", "property": "order", "stance": "count_on", "value": "sorted", "line": 2},
         {"module": "p.a", "thing": "p.b:use:x", "property": "may_be_none", "stance": "ensure", "value": "never empty", "line": 3},
         {"module": "p.c", "thing": "p.b:use:x", "property": "may_be_none", "stance": "ensure", "value": "may be empty", "line": 1},
         {"module": "p.c", "thing": "p.c:own:x", "property": "order", "stance": "count_on", "value": "sorted", "line": 1},
         {"module": "p.c", "thing": "p.c:sort_it:return", "property": "order", "stance": "ensure", "value": "sorted", "line": 2},
         {"module": "p.a", "thing": "p.c:sort_it:return", "property": "order", "stance": "count_on", "value": "sorted", "line": 4}]
    g = gaps(T)
    q.append(("a thing everyone counts on and nobody ensures is a gap", any(k == "GAP" and t == "p.b:use:x" and p == "order" for k, t, p, *_ in g)))
    q.append(("two ensures that disagree are a clash", any(k == "CLASH" and p == "may_be_none" for k, t, p, *_ in g)))
    q.append(("an ensured thing is no gap", not any(t == "p.c:sort_it:return" for k, t, *_ in g)))
    q.append(("counting on your own function is not a gap between parts", not any(t == "p.c:own:x" for k, t, *_ in g)))
    with contextlib.redirect_stdout(io.StringIO()): bad = main(["gaps", "/nonexistent.json"])
    q.append(("bad input is CANNOT TELL", bad == 2))
    for n, o in q: print("ok  " if o else "FAIL", n)
    return 0 if all(o for _, o in q) else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
