#!/usr/bin/env python3
"""code-map: graph an uploaded repo with graphify; stdlib ast fallback (Python only).
  map.py init PATH_OR_ZIP [--graph BUNDLE.zip] [--no-graphify] [--work DIR]
  map.py add FILE_OR_ZIP      (later uploads, same work dir, incremental update)
  map.py save [OUT.zip]       (small bundle: graph + sha1 manifest, no source)
  map.py def|callers|callees|affected NAME | outline|importers FILE | god-nodes | cycles | overview
  map.py query "words" | section "Heading"     (notes and .md/.txt docs too)
"""
import ast, hashlib, json, os, re, shutil, subprocess, sys, zipfile

WORK = "/tmp/code-map/work"
SKIP = {".git", "node_modules", "__pycache__", "venv", ".venv", "graphify-out", "dist", "build"}
TXT = "cm_txt"  # generated .md copies of .txt files (graphify skips .txt)
HEAD = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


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
        ds[:] = [d for d in ds if d not in SKIP and d != TXT]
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


def file_digest(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def user_files(work):
    for r, ds, fs in os.walk(work):
        ds[:] = [d for d in ds if d not in SKIP and d != TXT]
        for f in fs:
            if not f.startswith(".cm_"):
                yield os.path.relpath(os.path.join(r, f), work)


def manifest(work):
    return {p: file_digest(os.path.join(work, p)) for p in sorted(user_files(work))}


def is_head(lines, i):
    t = lines[i].strip()
    if not t or len(t) > 80:
        return None
    if i + 1 < len(lines) and re.fullmatch(r"(=|-|~){3,}", lines[i + 1].strip()):
        return t
    if len(t) > 3 and t.upper() == t and re.search(r"[A-Z]{3}", t) and not t.endswith((".", ",")):
        return t
    m = re.match(r"^(\d+(\.\d+)*[.)]?)\s+[A-Z].*", t)
    if m and len(t) < 60 and not t.endswith("."):
        return t
    return None


def sync_txt(work):
    """Make .md copies of .txt files under work/cm_txt/ (same line numbers when headings exist)."""
    n = 0
    for p in list(user_files(work)):
        if not p.lower().endswith(".txt"):
            continue
        lines = open(os.path.join(work, p), encoding="utf-8", errors="replace").read().split("\n")
        heads = [i for i in range(len(lines)) if is_head(lines, i)]
        out = os.path.join(work, TXT, p)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if heads:  # keep line numbers: heading line becomes '# ', underline line stays as text
            ls = list(lines)
            for i in heads:
                ls[i] = "# " + lines[i].strip()
            open(out + ".md", "w").write("\n".join(ls))
            n += 1
        else:  # ~80-line chunks named <file>#partN
            for k in range(0, len(lines), 80):
                body = "\n".join(lines[k:k + 80])
                open(f"{out}#part{k // 80 + 1}.md", "w").write(f"# {p}#part{k // 80 + 1} (lines {k + 1}-{k + len(lines[k:k + 80])})\n{body}")
            n += 1
    return n


def md_sections(work):
    secs = []
    for r, ds, fs in os.walk(work):
        ds[:] = [d for d in ds if d not in SKIP]
        for f in fs:
            if f.endswith(".md"):
                p = os.path.join(r, f)
                ls = open(p, encoding="utf-8", errors="replace").read().split("\n")
                fence = False
                for i, l in enumerate(ls):
                    if l.startswith("```"):
                        fence = not fence
                    m = None if fence else HEAD.match(l)
                    if m:
                        secs.append([os.path.relpath(p, work), i + 1, len(m.group(1)), m.group(2)])
    return secs


def fb_section(name, work):
    by = {}
    for f, l, lv, t in md_sections(work):
        by.setdefault(f, []).append((l, lv, t))
    hit = False
    for f, hs in by.items():
        ls = open(os.path.join(work, f), encoding="utf-8", errors="replace").read().split("\n")
        for j, (l, lv, t) in enumerate(hs):
            if name.lower() in t.lower():
                end = next((l2 for l2, lv2, _ in hs[j + 1:] if lv2 <= lv), len(ls) + 1)
                print(f"Section: {t}  [{f}:L{l}-L{end - 1}]\n" + "\n".join(ls[l - 1:end - 1]))
                hit = True
    if not hit:
        print("no heading matches " + name)


def update(work, g):
    sync_txt(work)
    r = sh([g, "update", "."], work)
    o = (r.stdout + r.stderr).strip().splitlines()[-4:]
    print("\n".join(o))
    return os.path.exists(os.path.join(work, "graphify-out", "graph.json"))


def save(work, out):
    man = manifest(work)
    gp = os.path.join(work, "graphify-out", "graph.json")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("manifest.json", json.dumps({"files": man}, separators=(",", ":")))
        for rel, arc in ((gp, "graph.json"), (os.path.join(work, ".cm_index.json"), "cm_index.json"), (os.path.join(work, ".cm_mode"), "mode")):
            if os.path.exists(rel):
                z.write(rel, arc)
    print(f"saved {out}: {os.path.getsize(out)} bytes, {len(man)} files")


def load_bundle(b, work):
    os.makedirs(os.path.join(work, "graphify-out"), exist_ok=True)
    with zipfile.ZipFile(b) as z:
        names = z.namelist()
        old = json.loads(z.read("manifest.json"))["files"]
        if "graph.json" in names:
            open(os.path.join(work, "graphify-out", "graph.json"), "wb").write(z.read("graph.json"))
        if "cm_index.json" in names:
            open(os.path.join(work, ".cm_index.json"), "wb").write(z.read("cm_index.json"))
        mode = z.read("mode").decode() if "mode" in names else "graphify"
    return old, mode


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
        for f, l, lv, t in md_sections(work):
            if f == arg or f.endswith(arg):
                print(f"{f}:{l}  {'#' * lv} {t}")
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
        print(f"{len(files)} py files, {len(idx['defs'])} defs, {len(idx['calls'])} calls, {len(md_sections(work))} md headings (ast fallback)")
        fallback("god-nodes", "", work)
    elif cmd == "section":
        fb_section(arg, work)
    elif cmd == "query":
        w = [x.lower() for x in arg.split()]
        for f, l, lv, t in md_sections(work):
            if any(x in t.lower() for x in w):
                print(f"{f}:{l}  {'#' * lv} {t}")
    else:
        print(f"'{cmd}' needs graphify (fallback supports def, callers, callees, outline, importers, god-nodes, overview, section, query)")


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
    def put(src):
        if src.endswith(".zip"):
            unzip(src, work)
        elif os.path.isdir(src) and os.path.realpath(src) != os.path.realpath(work):
            shutil.copytree(src, work, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*SKIP))
        elif os.path.isfile(src):
            shutil.copy(src, work)

    if a[0] == "save":
        save(work, a[1] if len(a) > 1 else "/tmp/code-map/graph-bundle.zip")
        return
    if a[0] in ("init", "add"):
        gb = None
        if "--graph" in a:
            i = a.index("--graph"); gb = a[i + 1]; del a[i:i + 2]
        if len(a) > 1:
            put(a[1])
        g = None if nog else ensure_graphify()
        if gb:
            old, m = load_bundle(gb, work)
            new = manifest(work)
            have = {p: h for p, h in new.items()}
            changed = [p for p in have if old.get(p) != have[p]]
            if not any(os.path.exists(os.path.join(work, p)) for p in old):
                print("graph only (no source uploaded): def/callers/outline work; line ranges need the source")
                open(mode, "w").write(m)
                print("mode:", m, "work:", work)
                return
            print(f"bundle: {len(changed)} of {len(have)} files changed or new")
            if not changed and m == "graphify":
                open(mode, "w").write(m)
                print("mode:", m, "work:", work, "(graph reused, no update)")
                return
        if g and update(work, g):
            open(mode, "w").write("graphify")
        else:
            sync_txt(work)
            idx = build_index(work)
            open(mode, "w").write("ast")
            print(f"fallback ast index: {len(idx['defs'])} defs, {len(md_sections(work))} md headings")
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
