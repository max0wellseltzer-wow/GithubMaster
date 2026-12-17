#!/usr/bin/env python3
"""code-map: graph an uploaded repo with graphify; stdlib ast fallback (Python only).
  map.py init PATH_OR_ZIP [--no-graphify] [--work DIR]
  map.py def|callers|callees|affected NAME | outline|importers FILE | god-nodes | cycles | overview | query "words"
"""
import ast, json, os, shutil, subprocess, sys, zipfile

WORK = "/tmp/code-map/work"
SKIP = {".git", "node_modules", "__pycache__", "venv", ".venv", "graphify-out", "dist", "build"}


def sh(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def unzip(z, dest):
    os.makedirs(dest, exist_ok=True)
    root = os.path.realpath(dest)
    with zipfile.ZipFile(z) as zf:
        for m in zf.namelist():
            if not os.path.realpath(os.path.join(root, m)).startswith(root + os.sep):
                sys.exit("unsafe path in zip: " + m)
        zf.extractall(dest)


def find_graphify():
    p = shutil.which("graphify")
    if p:
        return p
    cand = os.path.join(os.path.dirname(sys.executable), "graphify")
    return cand if os.path.exists(cand) else None


def ensure_graphify():
    g = find_graphify()
    if g:
        return g
    r = sh([sys.executable, "-m", "pip", "install", "-q", "graphifyy"], None)
    if r.returncode != 0:
        # try user install (read-only site-packages)
        r = sh([sys.executable, "-m", "pip", "install", "-q", "--user", "graphifyy"], None)
    if r.returncode != 0:
        print("pip failed: " + r.stderr.strip()[-200:], file=sys.stderr)
        return None
    g = find_graphify()
    if not g:
        u = os.path.join(os.path.expanduser("~"), ".local", "bin", "graphify")
        g = u if os.path.exists(u) else None
    return g


def source_py_files(work):
    for r, ds, fs in os.walk(work):
        ds[:] = [d for d in ds if d not in SKIP]
        for f in fs:
            if f.endswith(".py"):
                yield os.path.join(r, f)


def build_index(work):
    idx = {"defs": [], "calls": [], "imports": []}
    for p in source_py_files(work):
        rel = os.path.relpath(p, work)
        try:
            tree = ast.parse(open(p, encoding="utf-8", errors="replace").read())
        except SyntaxError:
            continue

        def walk(node, owner, cls):
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    name = (cls + "." if cls else "") + ch.name
                    kind = "class" if isinstance(ch, ast.ClassDef) else "def"
                    idx["defs"].append([rel, ch.lineno, kind, name, ch.name])
                    walk(ch, name, ch.name if kind == "class" else cls)
                    continue
                if isinstance(ch, ast.Call):
                    f = ch.func
                    n = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
                    if n:
                        idx["calls"].append([rel, ch.lineno, n, owner or "<module>"])
                elif isinstance(ch, ast.Import):
                    idx["imports"] += [[rel, ch.lineno, a.name] for a in ch.names]
                elif isinstance(ch, ast.ImportFrom):
                    idx["imports"].append([rel, ch.lineno, (ch.module or "") ])
                walk(ch, owner, cls)

        walk(tree, None, None)
    json.dump(idx, open(os.path.join(work, ".cm_index.json"), "w"))
    return idx


def load_index(work):
    p = os.path.join(work, ".cm_index.json")
    return json.load(open(p)) if os.path.exists(p) else build_index(work)


def fallback(cmd, arg, work):
    idx = load_index(work)
    if cmd == "def":
        for f, l, k, n, s in idx["defs"]:
            if arg in (s, n):
                print(f"{f}:{l}  {k} {n}")
    elif cmd == "callers":
        for f, l, n, o in idx["calls"]:
            if n == arg:
                print(f"{f}:{l}  in {o}")
    elif cmd == "callees":
        for f, l, n, o in idx["calls"]:
            if o == arg or o.endswith("." + arg):
                print(f"{f}:{l}  {n}()")
    elif cmd == "outline":
        for f, l, k, n, s in sorted(idx["defs"], key=lambda d: d[1]):
            if f == arg or f.endswith(arg):
                print(f"{f}:{l}  {k} {n}")
    elif cmd == "importers":
        mod = os.path.splitext(os.path.basename(arg))[0]
        for f, l, m in idx["imports"]:
            if m.split(".")[-1] == mod:
                print(f"{f}:{l}")
    elif cmd == "god-nodes":
        from collections import Counter
        c = Counter(n for _, _, n, _ in idx["calls"])
        for i, (n, k) in enumerate(c.most_common(10), 1):
            print(f"  {i}. {n} - called {k}x")
    elif cmd == "overview":
        files = {d[0] for d in idx["defs"]}
        print(f"{len(files)} py files, {len(idx['defs'])} defs, {len(idx['calls'])} calls (ast fallback)")
        fallback("god-nodes", "", work)
    else:
        print(f"'{cmd}' needs graphify (fallback supports def, callers, callees, outline, importers, god-nodes, overview)")


def main():
    a = sys.argv[1:]
    work = WORK
    if "--work" in a:
        i = a.index("--work"); work = a[i + 1]; del a[i:i + 2]
    nog = "--no-graphify" in a
    a = [x for x in a if x != "--no-graphify"]
    if not a:
        sys.exit(__doc__)
    os.makedirs(work, exist_ok=True)
    mode = os.path.join(work, ".cm_mode")
    if a[0] == "init":
        src = a[1]
        if src.endswith(".zip"):
            unzip(src, work)
        elif os.path.isdir(src) and os.path.realpath(src) != os.path.realpath(work):
            shutil.copytree(src, work, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*SKIP))
        g = None if nog else ensure_graphify()
        if g:
            r = sh([g, "update", "."], work)
            print((r.stdout + r.stderr).strip().splitlines()[-4:] and "\n".join((r.stdout + r.stderr).strip().splitlines()[-4:]))
            ok = os.path.exists(os.path.join(work, "graphify-out", "graph.json"))
        else:
            ok = False
        if ok:
            open(mode, "w").write("graphify")
        else:
            idx = build_index(work)
            open(mode, "w").write("ast")
            print(f"fallback ast index: {len(idx['defs'])} defs (Python only)")
        print("mode:", open(mode).read(), "work:", work)
        return
    cmd, rest = a[0], a[1:]
    m = open(mode).read() if os.path.exists(mode) else "none"
    if m == "none":
        sys.exit("run: map.py init <zip-or-dir> first")
    if m == "graphify":
        g = find_graphify() or ensure_graphify()
        if cmd == "overview":
            r = sh([g, "god-nodes"], work)
            rep = os.path.join(work, "graphify-out", "GRAPH_REPORT.md")
            print(r.stdout.strip())
            if os.path.exists(rep):
                print("".join(open(rep).readlines()[:25]))
            return
        r = sh([g, cmd] + rest, work)
        print((r.stdout + r.stderr).strip())
    else:
        fallback(cmd, rest[0] if rest else "", work)


main()
