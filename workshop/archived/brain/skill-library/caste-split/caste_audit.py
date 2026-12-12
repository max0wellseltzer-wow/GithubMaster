"""caste_audit.py - find code where several workers WRITE the same thing (the colony has many queens).

    python caste_audit.py <tree> [--json]      scan every .py under <tree>
    python caste_audit.py --selftest           planted good and bad colonies

A finding is a function handed to a pool or a thread (ProcessPoolExecutor / ThreadPoolExecutor .map/.submit,
multiprocessing Pool .map/.imap/.apply_async/.starmap, threading.Thread(target=...), Process(target=...)) whose body -
or the body of a function it calls ANYWHERE in the scanned tree, linked by name, two levels down - WRITES: a SQL
statement that changes data (INSERT / REPLACE / UPDATE / DELETE / CREATE / DROP / ALTER), a .commit(), an
open(..., 'w'/'a'/'x'), .write_text / .write_bytes, or a call whose name says it appends or saves (append_*, save*,
upsert*, write_*, record_*, apply; a bare list .append is not a write). Each such function is a worker that lays eggs:
two of them can wait on each other's locks or interleave writes. The fix is the caste split: the workers compute and
RETURN their writes; one process applies them (see SKILL.md).

Heuristic and static: it reads source, runs nothing, links calls by NAME (an over-approximation), and says CANDIDATE,
never "bug". A worker that writes only its own private file is a false positive; say so in the review. Stdlib only.
"""
from __future__ import annotations

import ast
import json
import os
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

POOL_METHODS = {"map", "submit", "imap", "imap_unordered", "starmap", "apply_async", "map_async", "starmap_async"}
WRITE_SQL = ("insert", "replace", "update", "delete", "create", "drop", "alter")
WRITE_CALLS = {"commit", "write_text", "write_bytes", "executemany", "executescript", "upsert", "apply"}
WRITE_PREFIXES = ("append_", "save", "_save", "upsert", "write_", "record_")
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "site-packages", ".mypy_cache", ".ruff_cache", "data"}
# names too common to link by name: hashlib's .update or a queue's .put would otherwise borrow some unrelated update()'s
# writes (2026-10-22: harvest.mirror.fetch was flagged through hashlib .update -> alpaca_daily.update)
COMMON = {"get", "run", "main", "__init__", "__enter__", "__exit__", "close", "read", "load", "format", "items", "keys",
          "values", "join", "split", "strip", "sorted", "len", "print", "list", "dict", "set", "str", "int", "float",
          "update", "put", "add", "pop", "copy", "sleep", "time", "now", "open", "exists", "is_file", "mkdir", "parse"}
_MEMO: dict[tuple[int, int], list[tuple[str, int, str]]] = {}
Index = dict[str, list[tuple[str, ast.AST]]]


def _call_name(node: ast.AST) -> str:
    f = node.func if isinstance(node, ast.Call) else node
    if isinstance(f, ast.Attribute):
        return f.attr
    if isinstance(f, ast.Name):
        return f.id
    return ""


def _writes(fn: ast.AST) -> list[tuple[int, str]]:
    """Write evidence inside one function body: (line, what)."""
    out = []
    for n in ast.walk(fn):
        if not isinstance(n, ast.Call):
            continue
        name = _call_name(n)
        if name in ("execute", "executemany", "executescript") and n.args and isinstance(n.args[0], ast.Constant) \
                and isinstance(n.args[0].value, str):
            sql = n.args[0].value.lstrip().lower()
            if sql.startswith(WRITE_SQL):
                out.append((n.lineno, f"SQL {sql.split()[0].upper()}"))
            continue
        if name == "open":
            mode = n.args[1] if len(n.args) > 1 else next((k.value for k in n.keywords if k.arg == "mode"), None)
            if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and any(m in mode.value for m in "wax"):
                out.append((n.lineno, f"open(..., {mode.value!r})"))
            continue
        if name in WRITE_CALLS or name.startswith(WRITE_PREFIXES):
            out.append((n.lineno, f".{name}()"))
    return out


def _targets(tree: ast.Module) -> list[tuple[int, str, str]]:
    """(line, function name, how) for every function handed to a pool or a thread in this module."""
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        name = _call_name(n)
        fn = None
        how = ""
        if name in POOL_METHODS and n.args:
            fn, how = n.args[0], f".{name}"
        elif name in ("Thread", "Process"):
            for kw in n.keywords:
                if kw.arg == "target":
                    fn, how = kw.value, f"{name}(target=)"
        if isinstance(fn, ast.Name):
            out.append((n.lineno, fn.id, how))
        elif isinstance(fn, ast.Attribute):
            out.append((n.lineno, fn.attr, how))
    return out


def _index(tree: ast.Module, path: str) -> Index:
    idx: Index = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            idx.setdefault(n.name, []).append((path, n))
    return idx


def _evidence(fn: ast.AST, where: str, idx: Index, depth: int) -> list[tuple[str, int, str]]:
    """Writes in fn, plus (depth > 0) in any function of the scanned tree its calls name (cache.refresh -> every
    def refresh): linking by name over-approximates, which is fine for a CANDIDATE list."""
    key = (id(fn), depth)
    if key in _MEMO:                                      # each function is walked once per depth, not once per caller
        return _MEMO[key]
    ev = [(where, ln, w) for ln, w in _writes(fn)]
    if depth:
        for callee in {_call_name(c) for c in ast.walk(fn) if isinstance(c, ast.Call)} - COMMON:
            for path, sub in idx.get(callee, []):
                if sub is not fn:
                    ev += _evidence(sub, f"{path}:{callee}", idx, depth - 1)
    _MEMO[key] = ev
    return ev


def audit_source(src: str, path: str = "<src>", idx: Index | None = None, depth: int = 2) -> list[dict]:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    local = _index(tree, path)
    idx = idx if idx is not None else local
    found = []
    seen: set[tuple[str, int, str]] = set()
    for line, name, how in _targets(tree):
        fns = local.get(name) or []
        if not fns or (path, line, name) in seen:
            continue
        ev = _evidence(fns[0][1], name, idx, depth)
        if ev:
            seen.add((path, line, name))
            found.append({"file": path, "line": line, "worker": name, "handed_by": how,
                          "writes": sorted({f"{w}:{ln} {what}" for w, ln, what in ev})[:6]})
    return found


def _py_files(root: Path) -> Iterator[Path]:
    """Prunes skipped folders instead of entering them (2026-10-22: rglob into Autotrade's data took over 5 minutes)."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(".py"):
                yield Path(dirpath) / name


def audit_tree(root: Path) -> list[dict]:
    """Two passes: index every function in the tree, so a worker's call into another module is followed; then audit."""
    sources: dict[str, str] = {}
    idx: Index = {}
    for p in _py_files(root):
        try:
            src = p.read_text(encoding="utf-8", errors="replace")
            rel = str(p.relative_to(root))
            for k, v in _index(ast.parse(src), rel).items():
                idx.setdefault(k, []).extend(v)
            sources[rel] = src
        except (OSError, SyntaxError, ValueError):
            continue
    out = []
    for rel, src in sources.items():
        out += audit_source(src, rel, idx)
    return out


GOOD = '''
from concurrent.futures import ProcessPoolExecutor
def compute(x):
    return x * 2
def main(xs, con):
    with ProcessPoolExecutor(2) as pool:
        for r in pool.map(compute, xs):
            con.execute("INSERT INTO t VALUES (?)", (r,))     # the one writer, outside the workers
'''
BAD_SQL = '''
from concurrent.futures import ProcessPoolExecutor
import sqlite3
def work(x):
    con = sqlite3.connect("shared.db")
    con.execute("REPLACE INTO t VALUES (?)", (x,))
    con.commit()
def main(xs):
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(work, xs))
'''
BAD_INDIRECT = '''
import threading
def _save(path, x):
    open(path, "a").write(str(x))
def worker(x):
    _save("log.txt", x)
def main():
    threading.Thread(target=worker, args=(1,)).start()
'''
LOCAL_LIST = '''
from concurrent.futures import ProcessPoolExecutor
def work(x):
    out = []
    out.append(x * 2)
    return out
def main(xs):
    with ProcessPoolExecutor(2) as pool:
        return list(pool.map(work, xs))
'''
TWO_ON_A_LINE = BAD_SQL.replace("list(pool.map(work, xs))", "list(pool.map(work, xs) if pool else map(work, xs))")
STORE = '''
class Cache:
    def refresh(self, s):
        self.con.execute("REPLACE INTO t VALUES (?)", (s,))
'''
CLI = '''
from concurrent.futures import ProcessPoolExecutor
from store import Cache
def chunk(xs):
    c = Cache()
    for x in xs:
        c.refresh(x)
def main(chunks):
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(chunk, chunks))
'''


def selftest() -> int:
    checks = [
        ("a worker that only computes is clean", audit_source(GOOD) == []),
        ("a worker writing SQL is found", bool(audit_source(BAD_SQL)) and
         "SQL REPLACE" in " ".join(audit_source(BAD_SQL)[0]["writes"])),
        ("a worker's commit is found", ".commit()" in " ".join(audit_source(BAD_SQL)[0]["writes"])),
        ("a write one call down is found", [f["worker"] for f in audit_source(BAD_INDIRECT)] == ["worker"]),
        ("a thread target is followed", audit_source(BAD_INDIRECT)[0]["handed_by"] == "Thread(target=)"),
        ("unparseable source is skipped", audit_source("def (:") == []),
        ("a worker filling a local list is clean", audit_source(LOCAL_LIST) == []),
        ("two pool calls on one line are one finding", len(audit_source(TWO_ON_A_LINE)) == 1),
    ]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a.py").write_text(BAD_SQL, encoding="utf-8")
        for skip in (".venv", "data"):
            (Path(d) / skip).mkdir()
            (Path(d) / skip / "b.py").write_text(BAD_SQL, encoding="utf-8")
        checks.append(("a tree scan skips virtual environments and data", [f["file"] for f in audit_tree(Path(d))] ==
                       ["a.py"]))
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "store.py").write_text(STORE, encoding="utf-8")
        (Path(d) / "cli.py").write_text(CLI, encoding="utf-8")
        checks.append(("a write in another module is followed (the screener's case)",
                       [f["worker"] for f in audit_tree(Path(d))] == ["chunk"]))
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    bad = sum(not ok for _, ok in checks)
    print(f"CASTE AUDIT SELFTEST {'PASS' if not bad else 'FAIL'}: {len(checks) - bad}/{len(checks)}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if not argv:
        print(__doc__)
        return 2
    found = audit_tree(Path(argv[0]))
    if "--json" in argv:
        print(json.dumps(found, indent=1))
    else:
        for f in found:
            print(f"CANDIDATE {f['file']}:{f['line']} worker {f['worker']} (handed by {f['handed_by']})")
            for w in f["writes"]:
                print(f"    writes  {w}")
        print(f"{len(found)} worker(s) that write; each needs a review: shared target -> split the castes, "
              "private file -> fine")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
