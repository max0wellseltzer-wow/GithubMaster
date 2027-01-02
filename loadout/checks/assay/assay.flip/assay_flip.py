"""Flips one comparison or addition in a copy of the project and says whether the test notices.

    python -S -B .claude/hooks/assay_flip.py src.py test.py
    python assay_flip.py --selftest

Why: a passing test proves only that it passes, not that it notices a wrong result (card 285, crossed from lift.tests
and falsifier-view: lift.tests proves a test passes; this proves it can fail, by changing the code it covers).
The project (the git checkout's files, or without git the folder that holds both) is copied to a temp folder, so the
test finds its imports wherever it stands. The test runs there once with pytest as it is: red already, it says RED
ALREADY and judges nothing. Then the first ==, < or + in the copy of src.py is flipped (== to !=, < to >=, + to -)
with ast and the test runs again. It prints KILLED when the test fails on the mutant, SURVIVED when it still passes,
and NOTHING TO FLIP when the file has none of the three. The project itself is never written to: the selftest checks
the file's hash. A flip can make a loop endless, so a run has a time limit: 90 s as it is (then TOO SLOW), and for the
mutant five times the first run plus 10 s; running past it counts as noticed (KILLED). The test's whole process group
is stopped (idea: ruff stops its fix loop after a set number of rounds). Cost: 0 at start; two test runs per call.
Measured: not measured.
"""

from __future__ import annotations

import ast
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

FLIPS = {ast.Eq: ast.NotEq, ast.Lt: ast.GtE, ast.Add: ast.Sub}
LIMIT = 90.0  # seconds for the run before the flip; under a shell call's usual 120 s, so this run stops its own tests


class FlipFirst(ast.NodeTransformer):
    """Replaces the first matching operator in source order; `done` says whether one was found."""

    def __init__(self) -> None:
        self.done = False

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        for i, op in enumerate(node.ops):
            if not self.done and type(op) in FLIPS:
                node.ops[i] = FLIPS[type(op)]()
                self.done = True
        return self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        if not self.done and type(node.op) is ast.Add:
            node.op = ast.Sub()
            self.done = True
        return self.generic_visit(node)


def flipped_source(source: str) -> str | None:
    """The source with its first flip applied, or None when there is nothing to flip."""
    tree = FlipFirst()
    new = tree.visit(ast.parse(source))
    if not tree.done:
        return None
    return ast.unparse(ast.fix_missing_locations(new)) + "\n"


def copied(src: Path, test: Path, work: Path) -> tuple[Path, Path]:
    """The project copied into work; where src and test stand in the copy."""
    git = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(test.parent), capture_output=True, text=True)
    top = Path(git.stdout.strip()).resolve() if git.returncode == 0 else Path("/")
    if git.returncode or top not in src.parents:
        top = Path(os.path.commonpath([src.parent, test.parent]))
        shutil.copytree(top, work, dirs_exist_ok=True, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", "node_modules", ".venv", "venv", "__pycache__"))
    else:
        listed = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=str(top), capture_output=True, text=True)
        for name in {*filter(None, listed.stdout.split("\0")), src.relative_to(top).as_posix(), test.relative_to(top).as_posix()}:
            if (top / name).is_file():
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(top / name, work / name)
    return work / src.relative_to(top), work / test.relative_to(top)


def stop(run: subprocess.Popen) -> None:
    """Ends the run and what it started: a test's own children would otherwise go on looping."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(run.pid)], capture_output=True)
    else:
        try:
            os.killpg(run.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    run.wait()


def green(work: Path, src: Path, test: Path, limit: float) -> bool | None:
    """True when the copied test passes, None when it ran past the limit. The copy's code comes first on the path, before an editable install of the project."""
    home = src.parent
    while (home / "__init__.py").is_file():
        home = home.parent
    paths = os.pathsep.join(filter(None, [str(home), str(work), os.environ.get("PYTHONPATH", "")]))
    run = subprocess.Popen([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(test)], cwd=str(work),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                           env={**os.environ, "PYTHONPATH": paths, "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        return run.wait(limit) == 0
    except subprocess.TimeoutExpired:
        return None
    finally:
        if run.returncode is None:
            stop(run)


def judge(src: Path, test: Path, limit: float = LIMIT) -> str:
    """KILLED, SURVIVED, RED ALREADY, TOO SLOW or NOTHING TO FLIP for one source file and its test file."""
    text = flipped_source(src.read_text(encoding="utf-8"))
    if text is None:
        return "NOTHING TO FLIP"
    with tempfile.TemporaryDirectory(prefix="flip-", ignore_cleanup_errors=True) as folder:
        work = Path(folder).resolve()
        mutant, check = copied(src.resolve(), test.resolve(), work)
        began = time.monotonic()
        first = green(work, mutant, check, limit)
        if not first:
            return "TOO SLOW" if first is None else "RED ALREADY"
        again = min(limit, 10 + 5 * (time.monotonic() - began))
        mutant.write_text(text, encoding="utf-8")
        return "SURVIVED" if green(work, mutant, check, again) else "KILLED"


def selftest() -> int:
    bad = []
    work = Path(tempfile.mkdtemp()).resolve()
    src = work / "addmod.py"
    src.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    test = work / "test_addmod.py"
    test.write_text("from addmod import add\n\ndef test_add():\n    assert add(1, 2) == 3\n", encoding="utf-8")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    bad += ["a test that checks the result did not kill the flip"] * (judge(src, test) != "KILLED")
    bad += ["the source file changed"] * (hashlib.sha256(src.read_bytes()).hexdigest() != digest)
    lazy = work / "lazymod.py"
    lazy.write_text("def g(x):\n    y = x + 1\n    return 42\n", encoding="utf-8")
    lazy_test = work / "test_lazymod.py"
    lazy_test.write_text("from lazymod import g\n\ndef test_g():\n    assert g(0) == 42\n", encoding="utf-8")
    bad += ["a test that ignores the flipped line did not survive"] * (judge(lazy, lazy_test) != "SURVIVED")
    plain = work / "constmod.py"
    plain.write_text("VALUE = 'text'\n", encoding="utf-8")
    bad += ["a file with nothing to flip was judged"] * (judge(plain, lazy_test) != "NOTHING TO FLIP")
    # code under src/, tests under tests/ (2026-12-24: the copied test could not import, and every crash read as KILLED)
    (work / "src" / "kit").mkdir(parents=True)
    (work / "tests").mkdir()
    (work / "src" / "kit" / "__init__.py").write_text("", encoding="utf-8")
    deep = work / "src" / "kit" / "sums.py"
    deep.write_text("from . import __name__ as home\n\ndef add(a, b):\n    return a + b\n", encoding="utf-8")
    head = ("import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))\n"
            "from kit import sums\n\ndef test_it():\n    ")
    for name, body, want in (("good", "assert sums.add(1, 2) == 3", "KILLED"), ("weak", "assert callable(sums.add)", "SURVIVED"),
                             ("red", "assert sums.add(1, 2) == 4", "RED ALREADY")):
        spread = work / "tests" / f"test_{name}.py"
        spread.write_text(head + body + "\n", encoding="utf-8")
        got = judge(deep, spread)
        bad += [f"src/ and tests/ apart, {name} test: {got}, not {want}"] * (got != want)
    # a flip can make a loop endless: "!=" is not flipped, "+" is, and i then walks away from n
    loop = work / "loopmod.py"
    loop.write_text("def count(n):\n    i = 0\n    while i != n:\n        i = i + 1\n    return i\n", encoding="utf-8")
    loop_test = work / "test_loopmod.py"
    loop_test.write_text("from loopmod import count\n\ndef test_count():\n    assert count(3) == 3\n", encoding="utf-8")
    got = judge(loop, loop_test, limit=20)
    bad += [f"a flip that loops for ever: {got}, not KILLED"] * (got != "KILLED")
    loop_test.write_text("import time\n\ndef test_slow():\n    time.sleep(60)\n", encoding="utf-8")
    got = judge(loop, loop_test, limit=3)
    bad += [f"a test slower than the limit before any flip: {got}, not TOO SLOW"] * (got != "TOO SLOW")
    for item in bad:
        print("  " + item)
    print("ASSAY.FLIP FAILED" if bad else "ASSAY.FLIP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 3:
        sys.exit("usage: assay_flip.py src.py test.py")
    print(judge(Path(sys.argv[1]), Path(sys.argv[2])))
