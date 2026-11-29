"""Find test assertions that cannot fail (or can pass for the wrong reason). Reads Python test files; changes nothing.

    python weak_asserts.py <file or folder> [...]        exit 1 if any ERROR, 0 otherwise

ERROR (the assert can never fail):
  always-true      `assert True`, `assert "text"`, `assert (x, "message")` (a non-empty tuple is always true)
  or-constant      `assert a or True` / `... or "x"`: one branch is a truthy constant
  self-compare     `assert x == x` (both sides the same expression)
  dead-assert      an assert inside `if False:` / `if 0:`
WARN (can pass for the wrong reason; read it):
  or-branches      `assert a or b`: either branch passes the test - is that really meant?
  ifexp            `assert (p if c else q)`: a conditional expression inside an assert
  bare-in          `assert "check passed" in out` with a short needle (< 12 chars) checked against a whole output:
                   it may also match another message ("check passed" inside "...the clone's check passed on")
Each finding prints `file:line kind: source`. Born from 2026-10-12/13, when four such asserts were written in two days.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ERRORS = {"always-true", "or-constant", "self-compare", "dead-assert"}


def truthy_constant(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return bool(node.value)
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)) and node.elts:
        return True
    return False


def scan_source(source: str, name: str = "<src>") -> list[tuple[int, str, str]]:
    tree = ast.parse(source, filename=name)
    lines = source.splitlines()
    found: list[tuple[int, str, str]] = []

    def say(node: ast.AST, kind: str) -> None:
        line = getattr(node, "lineno", 0)
        found.append((line, kind, lines[line - 1].strip() if 0 < line <= len(lines) else ""))

    dead: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Constant) and not node.test.value:
            for inner in node.body:
                for sub in ast.walk(inner):
                    if isinstance(sub, ast.Assert):
                        dead.add(id(sub))
                        say(sub, "dead-assert")
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assert) or id(node) in dead:
            continue
        t = node.test
        if truthy_constant(t):
            say(node, "always-true")
        elif isinstance(t, ast.BoolOp) and isinstance(t.op, ast.Or):
            say(node, "or-constant" if any(truthy_constant(v) for v in t.values) else "or-branches")
        elif isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], (ast.Eq, ast.Is, ast.GtE, ast.LtE)) \
                and ast.dump(t.left) == ast.dump(t.comparators[0]) \
                and not any(isinstance(n, ast.Call) for n in ast.walk(t.left)):   # f(x) == f(x) tests determinism
            say(node, "self-compare")
        elif isinstance(t, ast.IfExp):
            say(node, "ifexp")
        tests = t.values if isinstance(t, ast.BoolOp) else [t]
        for part in tests:
            if isinstance(part, ast.Compare) and len(part.ops) == 1 and isinstance(part.ops[0], ast.In) \
                    and isinstance(part.left, ast.Constant) and isinstance(part.left.value, str) \
                    and len(part.left.value) < 12 and isinstance(part.comparators[0], ast.Name):
                say(node, "bare-in")
    return sorted(set(found))


def files(args: list[str]) -> list[Path]:
    out: list[Path] = []
    for a in args:
        p = Path(a)
        out += sorted(p.rglob("test_*.py")) if p.is_dir() else [p]
    return out


def _selftest() -> bool:
    """Planted weak asserts in synthetic source (and one temp folder); writes nothing outside the temp dir."""
    import shutil
    import tempfile

    def kinds(src: str) -> set[str]:
        return {k for _, k, _ in scan_source(src)}
    ok: dict[str, bool] = {}
    ok["planted `assert True` is always-true"] = kinds("assert True\n") == {"always-true"}
    ok["planted tuple assert is always-true"] = kinds("assert (x == 1, 'msg')\n") == {"always-true"}
    ok["planted `or True` is or-constant"] = kinds("assert f() or True\n") == {"or-constant"}
    ok["planted x == x is self-compare"] = kinds("assert x == x\n") == {"self-compare"}
    ok["planted assert under if False is dead-assert"] = kinds("if False:\n    assert x == 1\n") == {"dead-assert"}
    ok["short needle in a whole output is bare-in"] = kinds("assert 'ok' in out\n") == {"bare-in"}
    ok["strong asserts pass clean"] = kinds("assert f(1) == 2\nassert x is not None\nassert f(x) == f(x)\n") == set()
    tmp = tempfile.mkdtemp(prefix="was_selftest_")
    try:
        d = Path(tmp)
        (d / "test_weak.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
        (d / "helper.py").write_text("assert True\n", encoding="utf-8")
        ok["a folder scan reads test_*.py only"] = [p.name for p in files([str(d)])] == ["test_weak.py"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    paths = files(argv)
    if not paths:
        print(__doc__)
        return 2
    errors = warns = 0
    for p in paths:
        try:
            hits = scan_source(p.read_text(encoding="utf-8", errors="replace"), str(p))
        except SyntaxError as e:
            print(f"{p}: cannot parse ({e.msg} at line {e.lineno})")
            continue
        for line, kind, src in hits:
            level = "ERROR" if kind in ERRORS else "WARN "
            errors += kind in ERRORS
            warns += kind not in ERRORS
            print(f"{level} {p}:{line} {kind}: {src[:120]}")
    print(f"{len(paths)} file(s): {errors} error(s), {warns} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
