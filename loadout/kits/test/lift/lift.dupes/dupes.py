"""dupes: groups the test functions that say the same thing in other names of their own.

    python dupes.py <dir>          prints each group of two or more tests, then the count; exit 0
    python dupes.py --selftest

Card 292 (test/lift; bred from lift.antigram x five-bin-test-triage, heterosis: antigram spots one bad test, the child
finds tests whose bodies say the same thing twice). It asks: which tests say the same thing twice? Every function named
test* in every test_*.py under <dir>, also inside a class, is parsed with ast. Only names of its own are blanked (its
arguments and the variables it sets). What it calls, imports or reads from its file stays, with where it comes from, and
so do constants, fixtures and a class's own setUp and helpers: two tests that check other things are NOT a group. Run on
demand; no hook, no network.
Cost every session: 0 at start; one parse of the test files on demand. Measured: not measured. The card's kill test
(3 or more real duplicates in the repo's tests, and no false group) has not been run.
"""

from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path


FIXTURES = {"tmp_path", "tmpdir", "tmp_path_factory", "monkeypatch", "capsys", "capfd", "caplog", "request", "recwarn", "mocker"}
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


class Blank(ast.NodeTransformer):
    """Blanks the names the function sets itself (`own`); every other name is followed by where it comes from (`world`)."""

    def __init__(self, own: set, world: dict) -> None:
        self.own, self.world = own, world

    def visit_Name(self, node: ast.Name) -> ast.Name:
        name = "_" if node.id in self.own else self.world.get(node.id, node.id)
        return ast.copy_location(ast.Name(id=name, ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.arg:
        return ast.copy_location(ast.arg(arg="_" if node.arg in self.own else node.arg), node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        self.generic_visit(node)
        node.name = "_"
        return node

    visit_AsyncFunctionDef = visit_FunctionDef


def blanked(func: ast.AST, world: dict, fixtures: set, around: str) -> str:
    """A hash of the function with its own names blanked, and of `around` (its class); equal hashes mean the same test."""
    copy = ast.parse(ast.unparse(func)).body[0]
    own = {n.id for n in ast.walk(copy) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    own |= {n.arg for n in ast.walk(copy) if isinstance(n, ast.arg)} - fixtures
    said = ast.dump(Blank(own, world).visit(copy), include_attributes=False)
    return hashlib.sha256((around + said).encode("utf-8")).hexdigest()


def origins(tree: ast.Module) -> dict:
    """{name: where it comes from} for what a file imports or defines at its top: the module, or the definition itself."""
    found = {}
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            home = f"{'.' * node.level}{node.module}:" if isinstance(node, ast.ImportFrom) else ""
            found.update({a.asname or a.name.split(".")[0]: home + a.name for a in node.names})
        elif isinstance(node, (*FUNCS, ast.ClassDef)):
            found[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign):
            found.update({t.id: ast.dump(node.value) for t in node.targets if isinstance(t, ast.Name)})
    return found


def fixtures_in(trees: dict) -> set:
    """pytest's own fixture names and every function marked as a fixture."""
    return FIXTURES | {n.name for tree in trees.values() for n in ast.walk(tree) if isinstance(n, FUNCS)
                       and any("fixture" in ast.dump(d) for d in n.decorator_list)}


def scan(root: Path) -> dict:
    """{hash: [file::test, ...]} for every test function under root whose body hashes to the same value."""
    seen, trees = {}, {}
    for path in sorted([*root.rglob("test_*.py"), *root.rglob("conftest.py")]):
        if {"node_modules", ".venv", "venv", "site-packages"} & {*path.relative_to(root).parts}:
            continue
        try:
            trees[path] = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            continue
    fixtures = fixtures_in(trees)
    for path, tree in trees.items():
        world = origins(tree)
        for home in [tree, *(n for n in tree.body if isinstance(n, ast.ClassDef))]:
            inside = isinstance(home, ast.ClassDef)
            around = "".join(map(ast.dump, [*home.bases, *(n for n in home.body if not (
                isinstance(n, FUNCS) and n.name.startswith("test")))])) if inside else ""
            for node in home.body:
                if isinstance(node, FUNCS) and node.name.startswith("test") and path.name != "conftest.py":
                    seen.setdefault(blanked(node, world, fixtures, around), []).append(
                        f"{path.as_posix()}::{home.name + '::' if inside else ''}{node.name}")
    return {key: names for key, names in seen.items() if len(names) > 1}


def selftest() -> int:
    import tempfile
    top = Path(tempfile.mkdtemp(prefix="dupes-test-"))
    (top / "test_one.py").write_text("def test_a(x):\n    assert x + 1 == 2\n\ndef test_c():\n    assert 5 == 5\n",
                                     encoding="utf-8")
    (top / "test_two.py").write_text("def test_b(y):\n    assert y + 1 == 2\n\ndef test_d():\n    assert 5 == 6\n",
                                     encoding="utf-8")
    groups = list(scan(top).values())
    bad = []
    named = [sorted(name.rsplit("/", 1)[-1] for name in g) for g in groups]
    bad += ["renamed twin not grouped"] * (named != [["test_one.py::test_a", "test_two.py::test_b"]])
    bad += ["constant difference grouped"] * (any("test_d" in " ".join(g) for g in named))
    bad += ["plain helper counted as a test"] * (any("test_c" in " ".join(g) for g in named))
    # 2026-12-24: tests of different functions were grouped, copies inside a class were not seen
    (top / "test_three.py").write_text(
        "import unittest\nimport a, b\nfrom m import is_even, is_small\nLOW = 1\nHIGH = 9\n"
        "def test_even():\n    assert is_even(2)\ndef test_small():\n    assert is_small(2)\n"
        "def test_sorted():\n    assert sorted([2]) == [2]\ndef test_list():\n    assert list([2]) == [2]\n"
        "def test_mod_a():\n    assert a.load(1)\ndef test_mod_b():\n    assert b.load(1)\n"
        "def test_low():\n    assert LOW\ndef test_high():\n    assert HIGH\n"
        "def test_tmp(tmp_path):\n    assert tmp_path\ndef test_cap(capsys):\n    assert capsys\n"
        "class T(unittest.TestCase):\n    def test_in(self):\n        got = is_even(4)\n        self.assertTrue(got)\n"
        "    def test_again(self):\n        r = is_even(4)\n        self.assertTrue(r)\n"
        "class One(unittest.TestCase):\n    def setUp(self): self.x = 1\n    def test_x(self): self.assertTrue(self.x)\n"
        "class Two(unittest.TestCase):\n    def setUp(self): self.x = 2\n    def test_x(self): self.assertTrue(self.x)\n", encoding="utf-8")
    (top / "test_four.py").write_text("from other import is_even\ndef test_even():\n    assert is_even(2)\n", encoding="utf-8")
    named = [sorted(name.rsplit("/", 1)[-1] for name in g) for g in scan(top).values()]
    bad += [f"wrong groups: {named}"] * (sorted(named) != [["test_one.py::test_a", "test_two.py::test_b"],
                                                          ["test_three.py::T::test_again", "test_three.py::T::test_in"]])
    print("DUPES " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        print(__doc__.split("\n\n")[1].strip())
        sys.exit(2)
    found = scan(Path(sys.argv[1]))
    for names in found.values():
        print("group: " + ", ".join(names))
    print(f"{len(found)} group(s) of duplicate tests")
