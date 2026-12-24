"""flip.py - flip one operator at a time in a Python file and report which flips the tests do not catch.

    python3 -I flip.py <file.py> -- <test command ...>   [--limit 30] [--timeout 60]
    python3 -I flip.py --selftest

Flips: == <-> !=, < <-> >=, > <-> <=, and <-> or, True <-> False. The test command must pass first. Then, for up to
--limit flips spread over the file, one flip is written, the command runs (from the current folder), and the file is
put back. A flip the command still passes is a SURVIVOR: logic no test checks; the line is named. The original bytes
are restored whatever happens and compared at the end. Run on one file with the narrowest test command.
Ported from GithubMaster's mutate.flip for the claude.ai sandbox (no hook kit needed). Standard library only.
"""
import ast
import importlib.util
import os
import subprocess
import sys

SWAP_CMP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt}
SWAP_BOOL = {ast.And: ast.Or, ast.Or: ast.And}


def sites(tree):
    """(kind, node, index) for every flippable spot, in source order."""
    spots = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            spots += [("cmp", node, i) for i, op in enumerate(node.ops) if type(op) in SWAP_CMP]
        elif isinstance(node, ast.BoolOp):
            spots.append(("bool", node, 0))
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            spots.append(("const", node, 0))
    spots.sort(key=lambda s: (s[1].lineno, s[1].col_offset, s[2]))
    return spots


def mutant(source, n):
    """Source with flip number n applied, and the line it is on."""
    tree = ast.parse(source)
    kind, node, i = sites(tree)[n]
    if kind == "cmp":
        node.ops[i] = SWAP_CMP[type(node.ops[i])]()
    elif kind == "bool":
        node.op = SWAP_BOOL[type(node.op)]()
    else:
        node.value = not node.value
    return ast.unparse(tree), node.lineno


def passes(command, timeout, path=None):
    if path:
        stale = importlib.util.cache_from_source(os.path.abspath(path))
        if os.path.exists(stale):
            os.remove(stale)          # a same-second, same-size rewrite would otherwise import the old bytecode
    try:
        return subprocess.run(command, capture_output=True, timeout=timeout).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def run(path, command, limit=30, timeout=60):
    original = open(path, "rb").read()
    source = original.decode("utf-8")
    total = len(sites(ast.parse(source)))
    if not passes(command, timeout, path):
        return None, total, []
    step = max(1, total // limit) if total else 1
    picked = list(range(0, total, step))[:limit]
    survivors = []
    try:
        for n in picked:
            text, line = mutant(source, n)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            if passes(command, timeout, path):
                survivors.append(line)
    finally:
        with open(path, "wb") as f:
            f.write(original)
        passes(["true"], timeout, path)
    if open(path, "rb").read() != original:
        raise SystemExit("ERROR: %s was not restored byte for byte" % path)
    return len(picked), total, survivors


def selftest():
    import tempfile
    folder = tempfile.mkdtemp()
    code = os.path.join(folder, "m.py")
    with open(code, "w") as f:
        f.write("def big(x):\n    return x > 10\n\ndef odd(x):\n    return x % 2 == 1\n")
    check = os.path.join(folder, "t.py")
    with open(check, "w") as f:
        f.write("import sys\nsys.path.insert(0, %r)\nimport m\nassert m.big(11) and not m.big(3)\n" % folder)
    before = open(code, "rb").read()
    tried, total, survivors = run(code, [sys.executable, "-I", check])
    good = tried == 2 and total == 2 and survivors == [5] and open(code, "rb").read() == before
    print("selftest: ok" if good else "selftest FAILED: %r" % ((tried, total, survivors),))
    return 0 if good else 1


def main(args):
    if args == ["--selftest"]:
        return selftest()
    if "--" not in args or args.index("--") != 1:
        print(__doc__)
        return 2
    path, rest = args[0], args[2:]
    limit, timeout = 30, 60
    for flag in ("--limit", "--timeout"):
        if flag in rest:
            k = rest.index(flag)
            value = int(rest[k + 1])
            del rest[k:k + 2]
            limit, timeout = (value, timeout) if flag == "--limit" else (limit, value)
    tried, total, survivors = run(path, rest, limit, timeout)
    if tried is None:
        print("The test command fails before any flip; fix it first.")
        return 1
    for line in survivors:
        print("SURVIVOR line %d: a flip there did not fail the tests" % line)
    print("%d of %d flips tried, %d survived, %d caught" % (tried, total, len(survivors), tried - len(survivors)))
    return 1 if survivors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
