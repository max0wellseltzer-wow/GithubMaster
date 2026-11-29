"""cage_receipt - the mechanical half of a code-cage receipt.

    python cage_receipt.py <repo> [<base-ref>]      (base defaults to HEAD; the working tree is "after")

Diffs the repo against the base, parses every changed .py file twice (before, after) and prints what
changed: code vs test lines, new imports, impure calls in core code, swallowed excepts, library prints,
boolean-default parameters, and the longest / deepest changed function. A lens: it runs read-only git
commands and writes nothing. It judges nothing either - the bars are judged by whoever holds the card.

Its own cage: ONE WALK (each source is parsed and walked once, every metric rides that walk),
TABLE NOT TREE (the metrics are the RULES rows below), ZERO DEPENDENCIES (stdlib only).
"""
from __future__ import annotations

import ast
import importlib.util
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

IMPURE_PREFIXES = ("random.", "secrets.", "np.random.", "numpy.random.")
IMPURE_NAMES = frozenset({
    "datetime.now", "datetime.utcnow", "datetime.datetime.now", "datetime.datetime.utcnow",
    "date.today", "datetime.date.today", "time.time", "time.time_ns", "time.monotonic",
    "time.perf_counter", "uuid.uuid1", "uuid.uuid4", "os.urandom",
    "utc_now", "time.utc_now", "tv_core.time.utc_now",  # the workspace's own clock (tv_core.time)
})
NESTING = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.Match)
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


def dotted(node: ast.AST) -> str:
    """`a.b.c` for a Name/Attribute chain, '' for anything else (calls on calls, subscripts)."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    return ".".join([node.id, *reversed(parts)]) if isinstance(node, ast.Name) else ""


def is_impure(call: ast.Call) -> bool:
    name = dotted(call.func)
    return name in IMPURE_NAMES or name.startswith(IMPURE_PREFIXES)


def swallowed(h: ast.ExceptHandler) -> bool:
    return h.type is None or all(isinstance(s, ast.Pass) or
                                 (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
                                 for s in h.body)


def bool_defaults(a: ast.arguments) -> int:
    return sum(isinstance(d, ast.Constant) and isinstance(d.value, bool)
               for d in [*a.defaults, *a.kw_defaults] if d is not None)


# (metric, node type, count(node) -> int, which code it applies to). One row per metric; add rows, not branches.
RULES = (
    ("impure calls in core", ast.Call, is_impure, "core"),
    ("swallowed excepts", ast.ExceptHandler, swallowed, "code"),
    ("prints in library", ast.Call, lambda n: dotted(n.func) == "print", "core"),
    ("boolean-default params", ast.arguments, bool_defaults, "code"),
)


def role(path: str) -> str:
    p = PurePosixPath(path)
    if "tests" in p.parts or p.name.startswith("test_") or p.name == "conftest.py":
        return "test"
    return "shell" if p.name == "__main__.py" else "core"


def kind_of(path: str) -> str:
    """Line-count bucket: python by role, everything else 'other' (NET-NEGATIVE counts code only)."""
    return role(path) if path.endswith(".py") else "other"


def facts(source: str, path: str) -> tuple[Counter, dict[str, tuple[int, int, str]]]:
    """One walk: metric counts, imports, and {qualname: (lines, depth, shape)} for every function."""
    counts: Counter = Counter()
    funcs: dict[str, tuple[int, int, str]] = {}
    if not source:
        return counts, funcs
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        counts[f"UNPARSEABLE (line {e.lineno})"] += 1
        return counts, funcs
    kind = role(path)
    rules = [(m, t, f) for m, t, f, scope in RULES if scope == "code" and kind != "test" or scope == kind]

    def walk(node: ast.AST, qual: str, depth: int, deepest: list[int]) -> None:
        for metric, typ, count in rules:
            if isinstance(node, typ):
                counts[metric] += count(node)
        if kind != "test" and isinstance(node, (ast.Import, ast.ImportFrom)) and getattr(node, "level", 0) == 0:
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            counts.update(("import", n.split(".")[0]) for n in names)
        if isinstance(node, FUNCS + (ast.ClassDef,)):
            inner = f"{qual}.{node.name}" if qual else node.name
            box = [0]
            for child in ast.iter_child_nodes(node):
                walk(child, inner, 0, box)
            if isinstance(node, FUNCS):
                end = node.end_lineno or node.lineno
                funcs[inner] = (end - node.lineno + 1, box[0], ast.dump(node))
            deepest[0] = max(deepest[0], depth)
            return
        depth += isinstance(node, NESTING)
        deepest[0] = max(deepest[0], depth)
        for child in ast.iter_child_nodes(node):
            walk(child, qual, depth, deepest)

    walk(tree, "", 0, [0])
    return counts, funcs


def editable(module: str) -> bool:
    """A sibling project installed in editable mode (e.g. tv_core from <sibling project>): it resolves to
    source outside site-packages, so it is the workspace's own code, not a dependency."""
    try:
        spec = importlib.util.find_spec(module)
    except (ImportError, ValueError):
        return False
    return bool(spec and spec.origin and "site-packages" not in spec.origin and spec.origin != "built-in")


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    return out.stdout if out.returncode == 0 else ""


def receipt(repo: Path, base: str) -> str:
    lines = {"core": [0, 0], "shell": [0, 0], "test": [0, 0], "other": [0, 0]}
    changed: list[str] = []
    for row in git(repo, "diff", "--numstat", base).splitlines():
        added, deleted, path = row.split("\t", 2)
        if added != "-":
            lines[kind_of(path)][0] += int(added)
            lines[kind_of(path)][1] += int(deleted)
        changed.append(path)
    new_files = git(repo, "ls-files", "--others", "--exclude-standard").splitlines()
    for path in new_files:
        try:
            lines[kind_of(path)][0] += len((repo / path).read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeDecodeError):
            continue  # binary or vanished: no line count, still listed below
    before_all: Counter = Counter()
    after_all: Counter = Counter()
    grown: list[tuple[int, int, str]] = []
    for path in [p for p in changed + new_files if p.endswith(".py")]:
        target = repo / path
        after_src = target.read_text(encoding="utf-8", errors="replace") if target.exists() else ""
        before_c, before_f = facts(git(repo, "show", f"{base}:{path}"), path)
        after_c, after_f = facts(after_src, path)
        before_all += before_c
        after_all += after_c
        before_shapes = {shape for _, _, shape in before_f.values()}
        if role(path) != "test":  # BUDGET and nesting judge the code, not its tests
            grown += [(n, d, f"{path}:{q}") for q, (n, d, shape) in after_f.items() if shape not in before_shapes]
    delta = Counter(after_all)
    delta.subtract(before_all)
    imports = sorted(k[1] for k, v in delta.items() if isinstance(k, tuple) and v > 0 and k[1])
    origin = {m: "stdlib" if m in sys.stdlib_module_names else
              "local" if any((repo / c).exists() for c in (m, f"{m}.py", f"src/{m}")) or editable(m) else
              "THIRD-PARTY" for m in imports}
    code_add, code_del = lines["core"][0] + lines["shell"][0], lines["core"][1] + lines["shell"][1]
    longest = max(grown, default=(0, 0, "-"))
    deepest = max(grown, key=lambda g: (g[1], g[0]), default=(0, 0, "-"))
    metrics = {m: delta[m] for m, *_ in RULES}
    out = [
        f"cage receipt  {repo}  vs {base}  ({len(changed)} changed, {len(new_files)} untracked)",
        f"code   +{code_add} -{code_del}  net {code_add - code_del:+d}   "
        f"(core +{lines['core'][0]} -{lines['core'][1]}, shell +{lines['shell'][0]} -{lines['shell'][1]})",
        f"tests  +{lines['test'][0]} -{lines['test'][1]}",
        f"other files  +{lines['other'][0]} -{lines['other'][1]}  (non-.py: json, md, toml...)",
        "new imports in code: " + (", ".join(f"{m} ({o})" for m, o in origin.items()) or "none"),
        *(f"{m}: {v:+d}" for m, v in metrics.items()),
        *(f"{k}" for k in delta if isinstance(k, str) and k.startswith("UNPARSEABLE")),
        f"longest changed function: {longest[0]} lines  {longest[2]}",
        f"deepest changed function: nesting {deepest[1]}  {deepest[2]}",
        f"SUMMARY net {code_add - code_del:+d} code / +{lines['test'][0]} tests | "
        f"third-party imports {sum(o == 'THIRD-PARTY' for o in origin.values())} | "
        + " | ".join(f"{m} {v:+d}" for m, v in metrics.items())
        + f" | longest fn {longest[0]} | depth {deepest[1]}",
    ]
    return "\n".join(out)


def _selftest() -> bool:
    """Synthetic sources plus one throwaway git repo in a temp dir; never looks at a real repo."""
    import contextlib
    import io
    import shutil
    import tempfile
    ok: dict[str, bool] = {}
    ok["role / kind buckets"] = (role("pkg/mod.py"), role("tests/x.py"), role("pkg/test_a.py"), role("pkg/__main__.py"),
                                 kind_of("README.md")) == ("core", "test", "test", "shell", "other")
    planted = ("import random\ndef f(flag=True):\n    try:\n        x = random.random()\n    except Exception:\n"
               "        pass\n    print(x)\n")
    c_core, f_core = facts(planted, "pkg/mod.py")
    ok["planted impure call, swallowed except, print, bool default all counted in core"] = (
        c_core["impure calls in core"] == 1 and c_core["swallowed excepts"] == 1
        and c_core["prints in library"] == 1 and c_core["boolean-default params"] == 1)
    c_test, _ = facts(planted, "tests/test_mod.py")
    ok["the same source in a test file counts no core-only metric"] = (
        c_test["impure calls in core"] == 0 and c_test["prints in library"] == 0 and c_test["swallowed excepts"] == 0)
    clean, _ = facts("def g(n: int) -> int:\n    try:\n        return n + 1\n    except ValueError:\n        raise\n",
                     "pkg/g.py")
    ok["clean pure code counts nothing"] = all(clean[m] == 0 for m, *_ in RULES)
    ok["function lines and nesting depth"] = f_core["f"][:2] == (6, 1)
    bad, _ = facts("def broken(:\n", "pkg/b.py")
    ok["unparseable source is reported, not crashed"] = any(str(k).startswith("UNPARSEABLE") for k in bad)
    tmp = tempfile.mkdtemp(prefix="cage_selftest_")
    try:
        repo = Path(tmp)
        with contextlib.redirect_stdout(io.StringIO()):
            ok["a non-repo folder is REFUSED (exit 2)"] = main([tmp]) == 2
        if shutil.which("git") is None:
            print("SKIP git round-trip (git not on PATH)")
        else:
            def run(*a: str) -> None:
                subprocess.run(["git", "-C", tmp, "-c", "user.name=selftest", "-c", "user.email=selftest@invalid",
                                "-c", "commit.gpgsign=false", *a], capture_output=True, check=True)
            run("init", "-q")
            (repo / "mod.py").write_text("def a():\n    return 1\n", encoding="utf-8")
            run("add", "mod.py")
            run("commit", "-q", "-m", "base")
            (repo / "mod.py").write_text("import random\ndef a():\n    return random.random()\n", encoding="utf-8")
            (repo / "test_mod.py").write_text("def test_a():\n    assert 1\n", encoding="utf-8")
            rec = receipt(repo, "HEAD")
            ok["git round-trip: receipt sees the planted impure call and the new test"] = (
                "impure calls in core: +1" in rec and "tests  +2 -0" in rec and "random (stdlib)" in rec)
    finally:
        import os
        import stat

        def _force(func, path, _exc):   # git marks object files read-only; Windows refuses to delete those
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(tmp, **({"onexc": _force} if sys.version_info >= (3, 12) else {"onerror": _force}))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    repo, base = Path(argv[0]), (argv[1] if len(argv) > 1 else "HEAD")
    if not git(repo, "rev-parse", "--verify", f"{base}^{{commit}}"):
        print(f"REFUSED: {repo} is not a git repo, or {base!r} is not a commit there. "
              f"Pass the repo (or clone) root and a ref such as HEAD or HEAD~1.")
        return 2
    print(receipt(repo, base))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
