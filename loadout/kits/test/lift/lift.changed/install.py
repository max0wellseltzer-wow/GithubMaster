"""Before "done", the tests of the changed files are run: only the tests that import what changed, at session end.

    python <GithubMaster>/loadout/kits/test/lift/lift.changed/install.py <repo>
    python install.py --selftest

Installed through gate.base (gate.add): changed_tests.py goes to <repo>/.claude/hooks/ and is one line of the
check list, so the gate runs it when a session ends (and before a commit only if gate.base --commits is installed:
this piece does not install it). It reads uncommitted changes and commits not yet pushed (@{u}...HEAD), so a
session that commits before it stops is still tested. It sends the session back while a test
of a changed file fails. A test is a test_*.py file; it is chosen when it changed or imports a changed file's
module by name, directly or through other modules, or when a conftest.py or a dependency file changed. Why: a session that says "done" without running the tests near its change is the commonest
false "done" (ticket 18, family 10); running only those keeps the cost to the tests that can fail.
Cost every session: nothing at start; at session end, the time of the chosen tests (none when nothing they import
changed). Quality floor (the card's, on cost): at most 10% added. Kill test: no rise in right answers on the
headroom task. Neither is measured: the headroom task does not exist yet, so this piece has no bench row.
Seen on real data, 2026-11-24, a copy of brain's skill-library (21 test_*.py files, 987 other .py files): 21 of the
987 are imported by a test, each by exactly one, so a change to one of them runs one test: median 0.7 s, at most
5.5 s, against 24.8 s for all 21 (one, land-a-change/test_land.py, fails on the copy: 4 of its 11 tests). Files
named *_test.py are not taken as tests: in that library 2 of its 5 fail when run bare from its root (null_test.py,
force_test.py); smell_test.py, condition_test.py and folklore_test.py exit 0 (the checker's re-run). By name only: a module name two folders share picks the tests of
both (not seen in that library), and an import made by a string (importlib) is not seen.
Safe to run again.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

GATE = G / "checks" / "gate" / "gate.base" / "install.py"


def install(repo: Path) -> None:
    settings_merge.piece(GATE).add(settings_merge.repo_folder(repo).resolve(), HERE / "changed_tests.py", "lift.changed")


def more(repo: Path, git, files: dict) -> list:
    """A test that changed itself, `from pkg import mod`, a non-ASCII name, a subfolder, a commit not yet pushed."""
    bad = []

    def check(where: str = ".", *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/changed_tests.py"), *args],
                              cwd=repo / where, capture_output=True, text=True, encoding="utf-8", errors="replace")

    (repo / "src/b.py").write_text(files["src/b.py"], encoding="utf-8")
    (repo / "tests/test_b.py").write_text(files["tests/test_b.py"].replace("== 3", "== 2"), encoding="utf-8")
    done = check(".", "--dry")      # --dry: these two read the choice alone; the runs are checked above and below
    bad += [f"a test that changed itself was not run: {done.stdout!r}"] * ("1 of 2 tests import them: tests/test_b.py" not in done.stdout)
    news = {"pkg/__init__.py": "", "pkg/land.py": "def one():\n    return 1\n", "src/caf\u00e9.py": "v = 1\n",
            "tests/test_land.py": "from pkg import land\nassert land.one() == 1\n",
            "tests/test_cafe.py": "import sys\nsys.path.insert(0, 'src')\nfrom caf\u00e9 import v\nassert v == 1\n"}
    for name, text in news.items():
        # 2026-12-04: named in bytes, so a non-ASCII name can be made where the file-system encoding is ASCII (LC_ALL=C)
        path = Path(os.fsdecode(os.fsencode(repo) + os.sep.encode() + name.encode("utf-8")))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    done = check(".", "--dry")
    bad += [f"new untracked files did not choose their new tests: {done.stdout!r}"] * (
        "tests/test_cafe.py" not in done.stdout or "tests/test_land.py" not in done.stdout)
    remote = Path(tempfile.mkdtemp())
    git("init", "-q", "--bare", str(remote))
    git("add", "."), git("commit", "-qm", "more"), git("remote", "add", "origin", str(remote))
    git("push", "-q", "-u", "origin", "HEAD")
    done = check()
    bad += [f"with all pushed and clean, a test ran: {done.stdout!r}"] * (" 0 of 4 tests" not in done.stdout)
    (repo / "pkg/land.py").write_text("def one():\n    return 0\n", encoding="utf-8")
    done = check("src")
    bad += [f"run from a subfolder, `from pkg import land` did not choose test_land: {done.stdout!r}"] * (
        done.returncode != 1 or "FAILED tests/test_land.py" not in done.stdout)
    (repo / "pkg/land.py").write_text(news["pkg/land.py"], encoding="utf-8")
    Path(os.fsdecode(os.fsencode(repo) + os.sep.encode() + "src/caf\u00e9.py".encode("utf-8"))).write_bytes(b"v = 2\n")
    git("commit", "-qam", "break, not pushed")
    done = check()
    bad += [f"a committed but unpushed change (to a non-ASCII name) was not tested: {done.stdout!r}"] * (
        done.returncode != 1 or "FAILED tests/test_cafe.py" not in done.stdout)
    shutil.rmtree(remote, ignore_errors=True)
    # --changed names files by an absolute path, a path from a subfolder, or a package's __init__.py
    for label, name in (("an absolute path", str(repo / "pkg/land.py")), ("a path from a subfolder", "../pkg/land.py"),
                        ("a package's __init__.py", "../pkg/__init__.py")):
        done = check("src", "--dry", "--changed", name)
        bad += [f"--changed with {label} did not choose tests/test_land.py: {done.stdout!r}"] * ("tests/test_land.py" not in done.stdout)
    # outside git: every .py file under the folder but hidden folders is listed
    loose = Path(tempfile.mkdtemp())
    for name, text in {"src/a.py": "x = 1\n", "tests/test_a.py": "import a\n", ".hid/test_h.py": "import a\n"}.items():
        (loose / name).parent.mkdir(parents=True, exist_ok=True)
        (loose / name).write_text(text, encoding="utf-8")
    done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/changed_tests.py"), "--dry", "--changed", "src/a.py"],
                          cwd=loose, capture_output=True, text=True, encoding="utf-8", errors="replace")
    bad += [f"outside git, test_a was not the one test chosen (a hidden folder's test must not be): {done.stdout!r}"] * (
        "1 of 1 tests import them: tests/test_a.py" not in done.stdout)
    shutil.rmtree(loose, ignore_errors=True)
    # what an import of an import, a conftest.py and a dependency file reach
    far = Path(tempfile.mkdtemp())
    for name, text in {"b.py": "x = 1\n", "a.py": "import b\n", "install.py": "import b\n", "sub/install.py": "",
                       "test_a.py": "import a\n", "test_other.py": "import os\n", "test_inst.py": "import install\n",
                       "sub/test_s.py": "import os\n", "sub/conftest.py": "", "requirements.txt": ""}.items():
        (far / name).parent.mkdir(parents=True, exist_ok=True)
        (far / name).write_text(text, encoding="utf-8")
    for changed, want in (("b.py", "1 of 4 tests import them: test_a.py"),
                          ("sub/conftest.py", "1 of 4 tests import them: sub/test_s.py"),
                          ("requirements.txt", "4 of 4 tests"), ("sub/install.py", "1 of 4 tests import them: test_inst.py")):
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/changed_tests.py"), "--dry", "--changed",
                               changed], cwd=far, capture_output=True, text=True, encoding="utf-8", errors="replace")
        bad += [f"a change to {changed}: {done.stdout!r}"] * (want not in done.stdout)
    shutil.rmtree(far, ignore_errors=True)
    return bad


def brief(repo: Path, check) -> list:
    """A failure comes back short and pointed (2026-12-14, usage): each failing test once, its message, the line it
    failed at, the changed file it imports; a parametrized test's other cases counted; a script's caret lines dropped.
    One run of the check for both (each run is a cold pytest)."""
    import importlib.util
    bad, made = [], {"tests/test_m.py": "import sys\nsys.path.insert(0, 'src')\nfrom a import one\n\nif __name__ == '__main__':\n"
                                       "    got = one()\n    assert got == 1, f'one() gave {got}'\n"}   # pytest collects nothing: a script
    pytest = importlib.util.find_spec("pytest") is not None
    if pytest:
        made["tests/test_p.py"] = ("import sys\nsys.path.insert(0, 'src')\nimport pytest\nfrom a import one\n\n"
                                   "@pytest.mark.parametrize('n', [1, 2, 3])\ndef test_times(n):\n    assert one() * n == n\n")
    for name, text in made.items():
        (repo / name).write_text(text, encoding="utf-8")
    (repo / "src/a.py").write_text("def one():\n    return 0\n", encoding="utf-8")
    out = check().stdout
    block = lambda name: out.split(f"FAILED {name}", 1)[-1].split("\nFAILED ", 1)[0]  # noqa: E731
    if pytest:
        for want in (" (imports changed src/a.py)", "test_times (+2 more cases): assert (0 * 1) == 1", "at tests/test_p.py:8", "3 failed"):
            bad += [f"the pytest failure lacks {want!r}: {block('tests/test_p.py')!r}"] * (want not in block("tests/test_p.py"))
        bad += [f"the pytest failure is long: {block('tests/test_p.py')!r}"] * (len(block("tests/test_p.py").strip().splitlines()) > 5)
    script = block("tests/test_m.py")
    bad += [f"the script failure has caret lines, no place or no message: {script!r}"] * (
        "^^" in script or "at tests/test_m.py:7" not in script or "AssertionError: one() gave 0" not in script)
    for name in made:
        (repo / name).unlink()
    (repo / "src/a.py").write_text("def one():\n    return 1\n", encoding="utf-8")
    return bad


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    git = lambda *args: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo,  # noqa: E731
                                       capture_output=True, text=True)
    git("init", "-q", "--template=")
    for key, val in (("core.hooksPath", os.devnull), ("core.autocrlf", "false"), ("core.safecrlf", "false"), ("commit.gpgsign", "false")):
        git("config", key, val)                              # 2026-12-04: the fixture takes nothing from the machine's git config
    files = {"src/a.py": "def one():\n    return 1\n", "src/b.py": "def two():\n    return 2\n",
             "tests/test_a.py": "import sys\nsys.path.insert(0, 'src')\nfrom a import one\nassert one() == 1\n",
             "tests/test_b.py": "import sys\nsys.path.insert(0, 'src')\nimport b as B\nassert B.two() == 3\n"}
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
    git("add", "."), git("commit", "-qm", "t")
    install(repo)
    install(repo)
    lines = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["the check line is missing or written twice"] * (lines.count("changed_tests.py") != 1)

    def check() -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-S", "-B", ".claude/hooks/changed_tests.py"], cwd=repo, capture_output=True, text=True)

    git("add", "."), git("commit", "-qm", "installed")
    bad += ["with nothing changed, a test ran"] * ("0 of 2 tests" not in check().stdout)
    (repo / "src/a.py").write_text("def one():\n    return 1  # same\n", encoding="utf-8")
    done = check()
    bad += [f"a change to a.py did not run only test_a, which passes: {done.stdout!r}"] * (
        done.returncode != 0 or "1 of 2 tests import them: tests/test_a.py" not in done.stdout)
    (repo / "src/a.py").write_text("def one():\n    return 0\n", encoding="utf-8")
    done = check()
    bad += ["a broken a.py passed"] * (done.returncode != 1 or "FAILED tests/test_a.py" not in done.stdout)
    (repo / "src/a.py").write_text(files["src/a.py"], encoding="utf-8")
    (repo / "src/b.py").write_text("def two():\n    return 2  # test_b fails as committed\n", encoding="utf-8")
    bad += ["a change to b.py did not run test_b, imported as `import b as B`"] * ("FAILED tests/test_b.py" not in check().stdout)
    bad += brief(repo, check)
    bad += more(repo, git, files)
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("LIFT CHANGED FAILED" if bad else "LIFT CHANGED OK (only the tests that import what changed run; a failing one fails the check)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("lift.changed installed")
