"""write_only_log - files a code tree writes that no code ever reads back (backs the write-only-log skill).

Pass 1 parses every .py under the tree (ast) and records module-level NAME = <path expr> assignments.
Pass 2 finds every WRITE site and every READ site and resolves the path expression where it can:
  writes  open(P, 'a'|'w'|'x'...), io/codecs.open, P.open('a'|'w'), P.write_text, P.write_bytes,
          logging.FileHandler / RotatingFileHandler / TimedRotatingFileHandler(P)          (kind append|write)
  reads   open(P) / open(P, 'r'...), P.open(), P.read_text, P.read_bytes, any read*/load* call (read_csv,
          json.load is skipped since it takes a handle), P.glob/rglob(pat), glob.glob/iglob(pat)
Resolution: str literals, f-strings (holes -> *), Path(...)/os.path.join/`/`/+, .with_suffix/.joinpath/
.resolve/str(), names from the enclosing function (params with defaults too), the module, then a name defined
once at module level anywhere in the tree (covers `from config import LOG`). Unknown parts become *.
Each written basename is then classified:
  READ        a resolved read site (or glob) in the tree matches the basename
  MENTIONED   no resolved reader, but the basename appears in another code file (.py .bat .cmd .ps1 .sh .js
              .html .yml .toml), or more than once in its writer file - may be read indirectly
  WRITE-ONLY  nobody reads it and nobody names it
  UNRESOLVED  the basename could not be named (e.g. built from a variable)
  TEMP        *.tmp / .part / .partial / .lock - atomic-write temporaries that get renamed, not read
Size on disk = every file under the tree (and each --data-root) whose name matches the basename. Writes inside
_selftest/test_* functions and test files are skipped unless --include-tests. Log-like = append mode or a name
with log/ledger/journal/history/jsonl/.log.

    python write_only_log.py TREE [--data-root DIR ...] [--all] [--include-tests] [--json]
    python write_only_log.py --selftest
Read-only: it never opens a data file, it only stats names. Exit 0, 2 bad args.
"""
from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
import sys
import tempfile
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "site-packages", ".mypy_cache", ".pytest_cache"}
OTHER_CODE = {".bat", ".cmd", ".ps1", ".sh", ".js", ".html", ".yml", ".yaml", ".toml", ".cfg", ".ini"}
HANDLERS = {"FileHandler", "RotatingFileHandler", "TimedRotatingFileHandler", "WatchedFileHandler"}
LOGLIKE = re.compile(r"log|ledger|journal|history|audit|\.jsonl$", re.I)
TEMP = re.compile(r"\.(tmp|part|partial|lock)$", re.I)
TEST_FILE = re.compile(r"^(test_.*|.*_test|conftest)\.py$")


def walk(root: Path):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            yield Path(dp) / fn


def _parse(p: Path):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ast.parse(p.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, ValueError, OSError):
        return None


def _fname(node) -> str:
    f = node.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


class Resolver:
    def __init__(self, glob_names: dict):
        self.glob = glob_names

    def __call__(self, node, env: dict, depth: int = 0) -> str:
        if node is None or depth > 8:
            return "*"
        r = lambda n: self(n, env, depth + 1)  # noqa: E731
        if isinstance(node, ast.Constant):
            return node.value if isinstance(node.value, str) else "*"
        if isinstance(node, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else "*"
                           for v in node.values)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return r(node.left) + "/" + r(node.right)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return r(node.left) + r(node.right)
        if isinstance(node, ast.Name):
            if node.id in env:                            # a local with no resolvable value shadows the module
                return self(env[node.id], env, depth + 1) if isinstance(env[node.id], ast.AST) else "*"
            g = self.glob.get(node.id)
            return g if isinstance(g, str) else "*"
        if isinstance(node, ast.Attribute):
            key = f"self.{node.attr}" if isinstance(node.value, ast.Name) and node.value.id == "self" else None
            if key and key in env:
                return self(env[key], env, depth + 1)
            return "*"
        if isinstance(node, ast.Call):
            fn, f = _fname(node), node.func
            if fn in ("Path", "PurePath", "PosixPath", "WindowsPath", "join") and node.args:
                return "/".join(r(a) for a in node.args)
            if fn in ("home", "cwd") and not node.args:
                return "~"
            if fn in ("str", "fspath", "abspath", "normpath", "expanduser") and node.args:
                return r(node.args[0])
            if isinstance(f, ast.Attribute):
                base = r(f.value)
                if fn in ("resolve", "absolute", "expanduser"):
                    return base
                if fn == "joinpath":
                    return "/".join([base] + [r(a) for a in node.args])
                if fn == "with_suffix" and node.args:
                    return re.sub(r"\.[^./*]*$", "", base) + r(node.args[0])
                if fn == "with_name" and node.args:
                    return base.rsplit("/", 1)[0] + "/" + r(node.args[0])
            return "*"
        return "*"


def basename(path: str) -> str:
    b = re.split(r"[\\/]", path.strip())[-1]
    return re.sub(r"\*+", "*", b)


def _mode(call, pos: int) -> str:
    if len(call.args) > pos and isinstance(call.args[pos], ast.Constant) and isinstance(call.args[pos].value, str):
        return call.args[pos].value
    for k in call.keywords:
        if k.arg == "mode" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str):
            return k.value.value
    return "r" if len(call.args) <= pos and not any(k.arg == "mode" for k in call.keywords) else "?"


def _assigns(body_nodes) -> dict:
    env = {}
    for n in body_nodes:
        for sub in ast.walk(n):
            if isinstance(sub, ast.Assign):
                for t in sub.targets:
                    if isinstance(t, ast.Name):
                        env[t.id] = sub.value
                    elif isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                        env[f"self.{t.attr}"] = sub.value
            elif isinstance(sub, ast.AnnAssign) and sub.value is not None and isinstance(sub.target, ast.Name):
                env[sub.target.id] = sub.value
            elif isinstance(sub, ast.NamedExpr) and isinstance(sub.target, ast.Name):
                env[sub.target.id] = sub.value
            elif isinstance(sub, ast.withitem) and isinstance(sub.optional_vars, ast.Name):
                env.setdefault(sub.optional_vars.id, None)
    return env


def _params(fn) -> dict:
    a = fn.args
    pos = a.posonlyargs + a.args
    env = {p.arg: None for p in pos + a.kwonlyargs}
    for p, d in zip(pos[len(pos) - len(a.defaults):], a.defaults):
        env[p.arg] = d
    for p, d in zip(a.kwonlyargs, a.kw_defaults):
        if d is not None:
            env[p.arg] = d
    return env


def module_names(tree) -> dict:
    return {k: v for k, v in _assigns([n for n in tree.body if not isinstance(n, (ast.FunctionDef,
                                                                                    ast.AsyncFunctionDef,
                                                                                    ast.ClassDef))]).items()
            if v is not None and not k.startswith("self.")}


class Param(tuple):
    """A path that is a bare function parameter: (module stem, function, positional index without self, name)."""


def _walk(tree, stem: str, on_call) -> None:
    """Scope-aware walk: on_call(call, env, in_test) for every Call, env = module + enclosing function names;
    a parameter without a default is bound to a Param marker."""
    def visit(node, env, in_test):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                prm = _params(child)
                names = [a.arg for a in child.args.posonlyargs + child.args.args]
                names = names[1:] if names and names[0] in ("self", "cls") else names
                for k, v in prm.items():
                    if v is None:
                        prm[k] = Param((stem, child.name, names.index(k) if k in names else -1, k))
                body = {k: v for k, v in _assigns(child.body).items()
                        if not (isinstance(prm.get(k), Param) and (v is None or any(          # path = Path(path)
                            isinstance(s, ast.Name) and s.id == k for s in ast.walk(v))))}
                local = {**env, **prm, **body}
                visit(child, local, in_test or child.name.startswith(("_selftest", "selftest", "test_")))
                continue
            if isinstance(child, ast.ClassDef):
                cls_env = {**env, **{k: v for k, v in _assigns(child.body).items() if k.startswith("self.")}}
                visit(child, cls_env, in_test or child.name.startswith("Test"))
                continue
            if isinstance(child, ast.Call):
                on_call(child, env, in_test)
            visit(child, env, in_test)
    visit(tree, module_names(tree), False)


def sites(tree, resolve: Resolver, include_tests: bool, stem: str = ""):
    """(op, kind, path, lineno) for every write ('w') and read ('r') site in one module; path is a resolved
    string, or a Param when it is a bare parameter of the enclosing function (resolved later at call sites)."""
    out = []

    def res(n, env):
        if n is None:
            return "*"
        m = n
        while isinstance(m, ast.Call):                   # see through Path(p), str(p), p.resolve() ...
            fn = _fname(m)
            if fn in ("Path", "PurePath", "str", "fspath") and len(m.args) == 1:
                m = m.args[0]
            elif fn in ("resolve", "absolute", "expanduser") and isinstance(m.func, ast.Attribute):
                m = m.func.value
            else:
                break
        if isinstance(m, ast.Name) and isinstance(env.get(m.id), Param):
            return env[m.id]
        return resolve(n, env)

    def classify(c, env, in_test):
        fn, f = _fname(c), c.func
        is_attr = isinstance(f, ast.Attribute)
        first = c.args[0] if c.args else None
        if fn == "open" and not is_attr or (is_attr and fn == "open" and isinstance(f.value, ast.Name)
                                            and f.value.id in ("io", "codecs")):
            m = _mode(c, 1)
            op = "w" if any(ch in m for ch in "awx+") and m != "r+" else "r"
            if op == "w" and in_test and not include_tests:
                return
            out.append((op, "append" if "a" in m else "write" if op == "w" else "read", res(first, env), c.lineno))
        elif is_attr and fn == "open":
            m = _mode(c, 0)
            op = "w" if any(ch in m for ch in "awx") else "r"
            if op == "w" and in_test and not include_tests:
                return
            out.append((op, "append" if "a" in m else "write" if op == "w" else "read", res(f.value, env), c.lineno))
        elif is_attr and fn in ("write_text", "write_bytes"):
            if not (in_test and not include_tests):
                out.append(("w", "write", res(f.value, env), c.lineno))
        elif fn in HANDLERS and first is not None:
            if not (in_test and not include_tests):
                out.append(("w", "append", res(first, env), c.lineno))
        elif is_attr and fn in ("read_text", "read_bytes"):
            out.append(("r", "read", res(f.value, env), c.lineno))
        elif fn in ("glob", "rglob", "iglob") and first is not None:
            out.append(("r", "glob", res(first, env), c.lineno))
        elif re.match(r"^(read|load)", fn) and fn not in ("loads", "load") and first is not None:
            out.append(("r", "read", res(first, env), c.lineno))

    _walk(tree, stem, classify)
    return out


def call_sites(tree, stem: str, wanted: dict, resolve: Resolver) -> list:
    """For calls to functions in `wanted` {func: {(def_stem, idx, name), ...}} that this module can see (same
    module, `from def_stem import func`, or `def_stem.func(...)`), resolve the argument bound to each parameter.
    Returns [(Param, resolved_path, lineno)]."""
    imported = {((n.module or "").split(".")[-1], a.asname or a.name)          # (source module stem, local name)
                for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
    out = []

    def on_call(c, env, _in_test):
        fn = _fname(c)
        if fn not in wanted:
            return
        f = c.func
        for (dstem, idx, name) in wanted[fn]:
            visible = (dstem == stem or (isinstance(f, ast.Name) and (dstem, fn) in imported)
                       or (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == dstem))
            if not visible:
                continue
            arg = next((k.value for k in c.keywords if k.arg == name), None)
            if arg is None and 0 <= idx < len(c.args) and not any(isinstance(a, ast.Starred) for a in c.args[:idx + 1]):
                arg = c.args[idx]
            if arg is None:
                continue
            path = resolve(arg, env)
            if basename(path).strip("*"):
                out.append((Param((dstem, fn, idx, name)), path, c.lineno))
    _walk(tree, stem, on_call)
    return out


def py_mentions(p: Path, names: list, resolve: Resolver, write_lines: set) -> dict:
    """Count str literals naming each basename in one module, minus the ones that only DEFINE the written path
    (an assignment whose value resolves to that basename), sit on a write line, or are docstrings."""
    t = _parse(p)
    if t is None:
        return {}
    env = module_names(t)
    skip_ids, defs = set(), []
    for n in ast.walk(t):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
            skip_ids.add(id(n.value))
        elif isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            defs.append((n.lineno, getattr(n, "end_lineno", n.lineno), basename(resolve(n.value, env))))
    out = {}
    for n in ast.walk(t):
        if not (isinstance(n, ast.Constant) and isinstance(n.value, str)) or id(n) in skip_ids:
            continue
        for b in names:
            if b in n.value and n.lineno not in write_lines and not any(
                    a <= n.lineno <= e and db == b for a, e, db in defs):
                out[b] = out.get(b, 0) + 1
    return out


def scan(tree_root, data_roots=(), include_tests=False) -> dict:
    tree_root = Path(tree_root)
    if not tree_root.is_dir():
        raise FileNotFoundError(f"not a directory: {tree_root}")
    pys, others = [], []
    for p in walk(tree_root):
        if p.suffix == ".py":
            pys.append(p)
        elif p.suffix.lower() in OTHER_CODE:
            others.append(p)
    glob_defs = {}
    for p in pys:                                        # pass 1: module-level names across the tree
        t = _parse(p)
        if t is None:
            continue
        r0 = Resolver({})
        for k, v in module_names(t).items():
            val = r0(v, module_names(t))
            if basename(val).strip("*"):
                glob_defs.setdefault(k, set()).add(val)
    glob_names = {k: next(iter(v)) for k, v in glob_defs.items() if len(v) == 1}
    resolve = Resolver(glob_names)
    writes, readers, parse_fail, by_param = {}, [], 0, {}

    def add_write(path, kind, site, test_file):
        if test_file and not include_tests:
            return
        b = basename(path)
        w = writes.setdefault(b if b.strip("*") else f"<unresolved {site}>",
                              {"basename": b, "paths": set(), "kinds": set(), "sites": []})
        w["paths"].add(path)
        w["kinds"].add(kind)
        w["sites"].append(site)

    for p in pys:                                        # pass 2: sites
        t = _parse(p)
        if t is None:
            parse_fail += 1
            continue
        rel = str(p.relative_to(tree_root))
        in_test_file = bool(TEST_FILE.match(p.name)) or "tests" in p.relative_to(tree_root).parts
        for op, kind, path, line in sites(t, resolve, include_tests, p.stem):
            if isinstance(path, Param):                  # resolved at the call sites in pass 3
                by_param.setdefault(path, []).append((op, kind, f"{rel}:{line}", in_test_file))
            elif op == "r":
                readers.append((basename(path), f"{rel}:{line}"))
            else:
                add_write(path, kind, f"{rel}:{line}", in_test_file)
    wanted = {}
    for prm in by_param:
        wanted.setdefault(prm[1], set()).add((prm[0], prm[2], prm[3]))
    bound = set()
    for p in pys if wanted else []:                      # pass 3: one hop - bind parameter paths at call sites
        t = _parse(p)
        if t is None:
            continue
        rel = str(p.relative_to(tree_root))
        for prm, path, line in call_sites(t, p.stem, wanted, resolve):
            bound.add(prm)
            for op, kind, site, test_file in by_param.get(prm, []):
                if op == "r":
                    readers.append((basename(path), f"{site} via {rel}:{line}"))
                else:
                    add_write(path, kind, f"{site} via {rel}:{line}", test_file)
    for prm, uses in by_param.items():
        if prm not in bound:
            for op, kind, site, test_file in uses:
                if op == "w":
                    add_write("*", kind, site, test_file)
    rows = []
    for key, w in writes.items():
        b = w["basename"]
        row = {"basename": b, "paths": sorted(w["paths"]), "kinds": sorted(w["kinds"]), "sites": w["sites"],
               "readers": [], "mentions": 0, "files_on_disk": 0, "bytes": 0}
        if not b.strip("*"):
            row["status"] = "UNRESOLVED"
            rows.append(row)
            continue
        if TEMP.search(b):                               # atomic-write temporaries are renamed, not read
            row["status"] = "TEMP"
            rows.append(row)
            continue
        for rb, site in readers:
            if rb and rb.strip("*") and (rb == b or fnmatch.fnmatch(b, rb) or ("*" in b and fnmatch.fnmatch(rb, b))):
                row["readers"].append(site)
        row["status"] = "READ" if row["readers"] else "?"
        row["loglike"] = "append" in w["kinds"] or bool(LOGLIKE.search(b))
        rows.append(row)
    pending = {r["basename"]: r for r in rows if r["status"] == "?"}
    lit = [b for b in pending if "*" not in b]
    write_lines = {}
    for r in pending.values():
        for s in r["sites"]:
            for part in s.split(" via "):                # the writer line and the call site that binds it
                f, ln = part.rsplit(":", 1)
                write_lines.setdefault(f, set()).add(int(ln))
    for p in (pys + others) if lit else []:             # mentions of the literal basename anywhere in code
        rel = str(p.relative_to(tree_root))
        if p.suffix != ".py":
            try:
                txt = p.read_text(encoding="utf-8", errors="replace") if p.stat().st_size < 3_000_000 else ""
            except OSError:
                continue
            for b in lit:
                pending[b]["mentions"] += txt.count(b)
            continue
        for b, n in py_mentions(p, lit, resolve, write_lines.get(rel, set())).items():
            pending[b]["mentions"] += n
    for r in pending.values():
        r["status"] = "MENTIONED" if r["mentions"] else "WRITE-ONLY"
    want = {r["basename"]: r for r in rows if r["status"] in ("WRITE-ONLY", "MENTIONED")}
    wild = [b for b in want if "*" in b]
    for root in [tree_root, *map(Path, data_roots)]:     # size on disk: stat names only, never open data
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in (".git", "__pycache__")]
            for fn in fns:
                hits = ([want[fn]] if fn in want else []) + [want[b] for b in wild if fnmatch.fnmatch(fn, b)]
                for r in hits:
                    try:
                        r["bytes"] += os.stat(os.path.join(dp, fn)).st_size
                        r["files_on_disk"] += 1
                    except OSError:
                        pass
    order = {"WRITE-ONLY": 0, "MENTIONED": 1, "UNRESOLVED": 2, "TEMP": 3, "READ": 4}
    rows.sort(key=lambda r: (order[r["status"]], not r.get("loglike"), -r["bytes"], r["basename"]))
    return {"tree": str(tree_root), "py_files": len(pys), "parse_fail": parse_fail, "rows": rows,
            "counts": {s: sum(r["status"] == s for r in rows) for s in order}}


def _human(n: int) -> str:
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f}{u}" if u == "B" else f"{n:.1f}{u}"
        n /= 1024


def render(rep: dict, show_all: bool) -> str:
    c = rep["counts"]
    out = [f"# {rep['tree']}: {rep['py_files']} .py files ({rep['parse_fail']} unparseable); written basenames "
           + " ".join(f"{k} {v}" for k, v in c.items())]
    for r in rep["rows"]:
        if r["status"] in ("READ", "UNRESOLVED", "TEMP") and not show_all:
            continue
        tag = "LOG " if r.get("loglike") else "    "
        out.append(f"{r['status']:10s} {tag}{r['basename']:40s} {'/'.join(r['kinds']):12s} "
                   f"disk {r['files_on_disk']} file(s) {_human(r['bytes']):>8s}  mentions {r['mentions']}  "
                   f"writer {r['sites'][0]}" + (f" +{len(r['sites']) - 1}" if len(r["sites"]) > 1 else "")
                   + (f"  read by {r['readers'][0]}" if r["readers"] else ""))
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "pkg").mkdir()
        (root / "pkg" / "config.py").write_text('from pathlib import Path\nROOT = Path(__file__).parent\n'
                                                'AUDIT = ROOT / "audit_trail.jsonl"\n', encoding="utf-8")
        (root / "pkg" / "writer.py").write_text(
            "import json, logging\nfrom pathlib import Path\nfrom config import AUDIT\n"
            "LEDGER = Path('state') / 'skill_uses.jsonl'\n"
            "def log_use(name, path=LEDGER):\n    with open(path, 'a') as f:\n        f.write(name)\n"
            "def audit(x):\n    with AUDIT.open('a') as f:\n        f.write(x)\n"
            "def report(d):\n    out = Path('reports') / f'daily_{d}.html'\n    out.write_text('<p>')\n"
            "def cache(k):\n    Path('cache.json').write_text(json.dumps(k))\n"
            "def mystery(p):\n    open(p, 'w').write('x')\n"
            "def append_row(path, row):\n    path = Path(path)\n    with path.open('a') as f:\n        f.write(row)\n"
            "def peek(path):\n    return Path(path).read_text()\n"
            "def _selftest():\n    open('tmp_only.txt', 'w').write('x')\n"
            "logging.basicConfig(handlers=[logging.FileHandler('debug_trace.log')])\n", encoding="utf-8")
        (root / "pkg" / "reader.py").write_text(
            "import json\nfrom pathlib import Path\n"
            "def last():\n    return json.loads(Path('cache.json').read_text())\n"
            "def pages():\n    return sorted(Path('reports').glob('daily_*.html'))\n"
            "from writer import append_row, peek\n"
            "def fill(r):\n    append_row(Path('state') / 'fills.jsonl', r)\n    append_row('seen.jsonl', r)\n"
            "    return peek('seen.jsonl')\n", encoding="utf-8")
        (root / "tail.bat").write_text("type logs\\debug_trace.log\n", encoding="utf-8")
        (root / "pkg" / "broken.py").write_text("def f(:\n", encoding="utf-8")
        (root / "state").mkdir()
        (root / "state" / "skill_uses.jsonl").write_bytes(b"x" * 1234)
        rep = scan(root)
        R = {r["basename"]: r for r in rep["rows"]}
        ok["planted known answer: the appended ledger nobody reads is WRITE-ONLY with its 1234 bytes on disk"] = (
            R.get("skill_uses.jsonl", {}).get("status") == "WRITE-ONLY" and R["skill_uses.jsonl"]["bytes"] == 1234
            and R["skill_uses.jsonl"]["loglike"])
        ok["a path imported from another module resolves (AUDIT -> audit_trail.jsonl) and is write-only"] = (
            R.get("audit_trail.jsonl", {}).get("status") == "WRITE-ONLY")
        ok["read_text of the same literal makes cache.json READ"] = R.get("cache.json", {}).get("status") == "READ"
        ok["an f-string write is matched by a glob reader (daily_*.html READ)"] = (
            R.get("daily_*.html", {}).get("status") == "READ")
        ok["a log named only in a .bat file is MENTIONED, not write-only"] = (
            R.get("debug_trace.log", {}).get("status") == "MENTIONED")
        ok["a write to a bare parameter nobody binds is UNRESOLVED, not guessed"] = rep["counts"]["UNRESOLVED"] == 1
        ok["one hop: a parameter path is bound at an imported call site (fills.jsonl WRITE-ONLY, seen.jsonl READ)"] = (
            R.get("fills.jsonl", {}).get("status") == "WRITE-ONLY" and R.get("seen.jsonl", {}).get("status") == "READ")
        ok["writes inside _selftest are skipped by default"] = "tmp_only.txt" not in R
        ok["planted bad input: an unparseable .py is counted, not fatal"] = rep["parse_fail"] == 1
        try:
            scan(root / "nope")
            ok["planted bad input: a missing tree is refused"] = False
        except FileNotFoundError:
            ok["planted bad input: a missing tree is refused"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    argv = list(argv)
    data = []
    while "--data-root" in argv:
        i = argv.index("--data-root")
        data.append(argv[i + 1])
        del argv[i:i + 2]
    flags = {a for a in argv if a.startswith("--")}
    pos = [a for a in argv if not a.startswith("--")]
    if len(pos) != 1 or not Path(pos[0]).is_dir():
        print("bad args: need one existing TREE directory", file=sys.stderr)
        return 2
    rep = scan(pos[0], data, "--include-tests" in flags)
    if "--json" in flags:
        print(json.dumps(rep, indent=1, default=sorted))
    else:
        print(render(rep, "--all" in flags))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
