"""Harmony: the same code written twice, and the files every branch fights over, measured so the mess can only shrink.

Today's lesson: 25 threads built into deck in one day (101 modules, 224 ideas), and Max asked twice that it not turn
into a mess. Two kinds of mess can be counted by code:
  clones   a function whose body is another's with only names and literals changed (AST compared after renaming
           every local to its order of first use and every literal to its type). Each copy is a place a fix is
           made once and missed once.
  magnets  files that most merged PRs touched: each new PR collides there (deck train found cli.py in 5 of 6
           conflicting pairs of one wave). A magnet wants splitting, or a registry instead of one shared list.

    deck harmony [--top N] [--dir D] [--days N]
tests/test_harmony.py holds the clone count: it may go down, never up.
"""
import ast
import hashlib
import os
import subprocess

MIN_NODES = 40  # smaller bodies (a getter, a two-line guard) are idiom, not duplication
# plugins/ holds standalone copies of Deck code on purpose (50a99d1: "edit-guard plugin ... no Deck needed").
# _runs/ is untracked bench scratch full of copied repos: on the PC it failed 2 harmony tests (2026-12-09).
SKIP_DIRS = {".git", "__pycache__", "node_modules", "archived", "build", "dist", ".venv", "venv", "plugins", "_runs"}


class _Norm(ast.NodeTransformer):
    """Locals and arguments become v0, v1... by first use; literals become their type. Attribute names, calls to
    globals and keywords stay: they carry the meaning, so two functions that call different things never match."""
    def __init__(self, local: set):
        self.local, self.names = local, {}

    def _v(self, name: str) -> str:
        return self.names.setdefault(name, f"v{len(self.names)}")

    def visit_Name(self, n):
        return ast.copy_location(ast.Name(id=self._v(n.id) if n.id in self.local else n.id, ctx=n.ctx), n)

    def visit_arg(self, n):
        return ast.copy_location(ast.arg(arg=self._v(n.arg), annotation=None), n)

    def visit_Constant(self, n):
        return ast.copy_location(ast.Constant(value=type(n.value).__name__), n)


def _locals(fn) -> set:
    names = {a.arg for a in ast.walk(fn.args) if isinstance(a, ast.arg)}
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            names.add(n.id)
    return names


def shape(fn) -> tuple:
    """(digest, node count) of a function's normalized body, docstring dropped."""
    body = fn.body[1:] if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(
        getattr(fn.body[0], "value", None), ast.Constant) and isinstance(fn.body[0].value.value, str) else fn.body
    mod = ast.Module(body=[ast.parse(ast.unparse(s)).body[0] for s in body], type_ignores=[])
    args = ast.parse(f"def f({ast.unparse(fn.args)}): pass").body[0].args
    tree = _Norm(_locals(fn)).visit(ast.Module(body=[ast.FunctionDef(name="f", args=args, body=mod.body,
                                                                     decorator_list=[], returns=None,
                                                                     type_params=[])], type_ignores=[]))
    dump = ast.dump(tree, annotate_fields=False)
    return hashlib.sha1(dump.encode()).hexdigest()[:16], sum(1 for _ in ast.walk(tree))


def _vendored(d: str) -> set:
    """Files a folder's VENDORED marker lists ("COPY SOURCE" a line, SOURCE from the repo root): byte-for-byte
    copies a package ships so it runs without Deck. Not counted as clones; tests/test_harmony.py holds them identical
    to their source, so a copy cannot drift."""
    try:
        with open(os.path.join(d, "VENDORED"), encoding="utf-8") as f:
            return {ln.split()[0] for ln in f if ln.strip()}
    except OSError:
        return set()


def functions(root: str):
    """(relpath, name, first line, last line, node) for every def under root. A file that is a byte-for-byte copy of
    one read before (a plugin's vendored brace, kept in step by its test) is one source, not a clone: skipped."""
    seen = set()
    for d, subs, fs in os.walk(root):
        subs[:] = sorted(s for s in subs if s not in SKIP_DIRS and not s.startswith("."))
        vendored = _vendored(d)
        for f in sorted(fs):
            if not f.endswith(".py") or f in vendored:
                continue
            p = os.path.join(d, f)
            try:
                with open(p, encoding="utf-8") as fh:
                    src = fh.read()
                if src in seen:
                    continue
                seen.add(src)
                tree = ast.parse(src, p)
            except (SyntaxError, OSError, ValueError):
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield rel, n.name, n.lineno, n.end_lineno, n


def clones(root: str) -> list:
    """Clusters of 2+ same-shape functions, biggest waste first: [{lines, waste, at: [rel:line name]}]."""
    groups = {}
    for rel, name, a, z, fn in functions(root):
        try:
            key, size = shape(fn)
        except (SyntaxError, ValueError, TypeError, RecursionError):
            continue
        if size >= MIN_NODES:
            groups.setdefault(key, []).append((rel, a, z, name))
    out = []
    for members in groups.values():
        if len(members) > 1:
            lines = members[0][2] - members[0][1] + 1
            out.append({"lines": lines, "waste": lines * (len(members) - 1),
                        "at": [f"{r}:{a} {n}" for r, a, _, n in members]})
    return sorted(out, key=lambda c: (-c["waste"], c["at"]))


def magnets(root: str, days: int = 2, top: int = 5) -> list:
    """[(file, merged PRs that touched it)] over the last `days`, from first-parent merge commits."""
    p = subprocess.run(["git", "-C", root, "log", "--first-parent", "--merges", f"--since={days}.days",
                        "--format=@%H", "--name-only", "-m", "--diff-merges=first-parent"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    count = {}
    for ln in p.stdout.split("\n"):
        if ln and not ln.startswith("@"):
            count[ln] = count.get(ln, 0) + 1
    merges = p.stdout.count("@")
    return [(f, n, merges) for f, n in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:top]]


def main(a: list) -> int:
    from deck.base.args import flag
    top = int(flag(a, "--top", "8"))
    root = flag(a, "--dir", os.getcwd())
    days = int(flag(a, "--days", "2"))
    cs = clones(root)
    print(f"harmony: {len(cs)} clone cluster(s), {sum(c['waste'] for c in cs)} duplicated line(s)")
    for c in cs[:top]:
        print(f"  {c['waste']:>4} lines  {len(c['at'])} copies of {c['lines']}: " + ", ".join(c["at"]))
    mg = magnets(root, days)
    if mg:
        print(f"magnets (files the most merged PRs touched, last {days} days):")
        for f, n, m in mg:
            print(f"  {n:>3} of {m} merges  {f}")
    return 0
