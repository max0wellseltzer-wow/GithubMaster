"""same_tests.py - find test functions that say the same thing twice (same body once names are blanked).

    python3 -I same_tests.py <folder>       prints each group of 2+ tests, then the count; exit 0
    python3 -I same_tests.py --selftest

Every function named test* in every test_*.py or *_test.py under <folder> is parsed. Names (functions, arguments,
variables, attributes) are blanked; constants stay, so tests that differ by a value or an assert are not grouped.
Ported from GithubMaster's lift.dupes for the claude.ai sandbox (run it on an uploaded repo). Standard library only.
"""
import ast
import os
import sys


class Blank(ast.NodeTransformer):
    def visit_Name(self, node):
        return ast.copy_location(ast.Name(id="_", ctx=node.ctx), node)

    def visit_arg(self, node):
        node.arg = "_"
        node.annotation = None
        return node

    def visit_Attribute(self, node):
        self.generic_visit(node)
        node.attr = "_"
        return node


def shape(func):
    clone = ast.parse(ast.unparse(func)).body[0]
    clone.name = "_"
    clone.decorator_list = []
    if clone.body and isinstance(clone.body[0], ast.Expr) and isinstance(getattr(clone.body[0], "value", None), ast.Constant):
        clone.body = clone.body[1:] or [ast.Pass()]
    return ast.dump(Blank().visit(clone), annotate_fields=False)


def test_files(folder):
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv", ".venv")]
        for name in sorted(files):
            if name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py")):
                yield os.path.join(root, name)


def groups(folder):
    by_shape = {}
    for path in test_files(folder):
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                where = "%s:%d %s" % (os.path.relpath(path, folder), node.lineno, node.name)
                by_shape.setdefault(shape(node), []).append(where)
    return [sorted(v) for v in by_shape.values() if len(v) > 1]


def selftest():
    import tempfile
    folder = tempfile.mkdtemp()
    with open(os.path.join(folder, "test_a.py"), "w") as f:
        f.write("def test_one():\n    x = add(1, 2)\n    assert x == 3\n\n"
                "def test_two():\n    y = add(1, 2)\n    assert y == 3\n\n"
                "def test_three():\n    x = add(1, 2)\n    assert x == 4\n")
    found = groups(folder)
    good = len(found) == 1 and [w.split()[-1] for w in found[0]] == ["test_one", "test_two"]
    print("selftest: ok" if good else "selftest FAILED: %r" % found)
    return 0 if good else 1


def main(args):
    if args == ["--selftest"]:
        return selftest()
    if len(args) != 1:
        print(__doc__)
        return 2
    found = groups(args[0])
    for n, group in enumerate(found, 1):
        print("group %d:" % n)
        for where in group:
            print("  " + where)
    print("%d group(s) of tests with the same body" % len(found))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
