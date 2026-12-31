"""rerun_ci.py: reads a CI failure log, reruns each failed test once here, and labels it REAL or PASSES here.

    python -B rerun_ci.py <log file> [--repo <folder>] [--dry-run]
    gh run view <run id> --log-failed > ci.log && python -B rerun_ci.py ci.log     (the log is fetched by you)
    python -B rerun_ci.py --selftest

Idea #49 (2026-12-18): CI red on a PR, and the first move was a fix; tests.flaky already tells a flaky local failure
from a real one by one repeat. This takes the failures from a CI log instead of pytest's cache:
pytest lines (`FAILED a/b.py::test_x - ...`, `a/b.py::test_x FAILED`) and unittest lines (`FAIL: test_x
(pkg.mod.Case.test_x)`, `ERROR: ...`); GitHub's timestamp prefix and colours are stripped. Each is rerun once in --repo
(default: here): fail again = REAL; pass = PASSES, which is a flaky test or one that fails only on CI (its Python, its
system, its settings): one rerun of CI tells which. A test that is not here (another branch) is MISSING; unittest names
are looked for from the top folder, tests/ and test/. Offline: it reads a file and runs tests, nothing else. --dry-run
names the tests and runs none. Exit 0 when every failure PASSES here (or none found), 1 when any is REAL or MISSING (fix
those first) or on a --dry-run that found failures (not judged yet).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

STAMP = re.compile(r"^(?:[\w .-]*\t)*\d{4}-\d\d-\d\dT[\d:.]+Z\s")      # gh's "job\tstep\t2026-...Z " prefix
COLOUR = re.compile(r"\x1b\[[\d;]*m")
PYTEST = [re.compile(r"^(?:FAILED|ERROR)\s+(\S+::(?:\S+?\[.*?\](?= - |$)|.+?))(?: - .*)?$"), re.compile(r"^(\S+\.py::.+?)\s+FAILED\b"),
          re.compile(r"^ERROR\s+(\S+\.py)(?: - .*)?$")]
UNIT = re.compile(r"^(?:FAIL|ERROR):\s+(\w+)\s+\(([\w.]+)\)")


def failures(log: str) -> list[tuple[str, str]]:
    """[(kind, test id)] in the order the log names them, each once. kind: pytest or unittest."""
    found = []
    for raw in log.splitlines():
        line = STAMP.sub("", COLOUR.sub("", raw)).strip()
        for pattern in PYTEST:
            hit = pattern.match(line)
            if hit:
                found.append(("pytest", hit.group(1)))
                break
        else:
            hit = UNIT.match(line)
            if hit:
                name, where = hit.groups()
                where = name if "loader._FailedTest" in where else where       # a test file that could not be imported
                found.append(("unittest", where if f".{where}".endswith("." + name) else f"{where}.{name}"))
    return list(dict.fromkeys(found))


def present(repo: Path, kind: str, test: str) -> Path | None:
    """The folder the test is found from: the repo, or for a unittest name also tests/ and test/ (`discover -s tests`)."""
    if kind == "pytest":
        return repo if (repo / test.split("::", 1)[0]).is_file() else None
    parts = test.split(".")
    return next((top for top in (repo, repo / "tests", repo / "test") for n in range(1, len(parts) + 1)
                 if (top / Path(*parts[:n])).with_suffix(".py").is_file()), None)


def rerun(repo: Path, kind: str, test: str) -> str:
    top = present(repo, kind, test)
    if not top:
        return "MISSING"
    argv = ([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test] if kind == "pytest" else
            [sys.executable, "-B", "-m", "unittest", test])
    try:
        done = subprocess.run(argv, cwd=str(repo), capture_output=True, timeout=600, env={
            **os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(top), os.environ.get("PYTHONPATH", "")]))})
    except subprocess.TimeoutExpired:
        return "REAL"
    return "PASSES" if done.returncode == 0 else "REAL"


def main(argv: list) -> int:
    repo, args, rest = Path("."), [], list(argv)
    while rest:
        word = rest.pop(0)
        if word == "--repo" and rest:
            repo = Path(rest.pop(0))
        elif not word.startswith("--"):
            args.append(word)
    if not args:
        print(__doc__)
        return 2
    found = failures(Path(args[0]).read_text(encoding="utf-8", errors="replace"))
    if not found:
        print("RERUN.CI: no failed test named in the log (pytest or unittest lines)")
        return 0
    marks = {}
    for kind, test in found:
        marks[test] = "NOT RUN" if "--dry-run" in argv else rerun(repo.resolve(), kind, test)
        print(f"  {marks[test]:8} {kind:8} {test}")
    real = sum(m in ("REAL", "MISSING") for m in marks.values())
    passes = sum(m == "PASSES" for m in marks.values())
    print(f"RERUN.CI: {real} REAL or MISSING, {passes} PASS here, of {len(found)}" + (": fix the REAL ones first" if real else "") + (
        ". What passes here is flaky or fails only on CI: rerun CI once; red again, compare its Python, system and settings with these"
        if passes else ""))
    return 1 if real or "--dry-run" in argv else 0


def selftest() -> int:
    import tempfile
    bad = []
    log = ("build\ttest\t2026-12-18T07:00:01.1234567Z FAILED tests/test_a.py::test_real - AssertionError\n"
           "tests/test_a.py::test_flaky FAILED\n"
           "FAILED tests/test_a.py::test_real - again\n"
           "FAIL: test_unit (pkg.test_b.Case.test_unit)\n"
           "ERROR: test_gone (gone.test_c.Case)\n"
           "ok: test_fine\n")
    got = failures(log)
    want = [("pytest", "tests/test_a.py::test_real"), ("pytest", "tests/test_a.py::test_flaky"),
            ("unittest", "pkg.test_b.Case.test_unit"), ("unittest", "gone.test_c.Case.test_gone")]
    bad += [f"parsed {got}"] * (got != want)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "pkg").mkdir()
        (repo / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (repo / "pkg" / "test_b.py").write_text(
            "import pathlib, unittest\n"
            "class Case(unittest.TestCase):\n"
            "    def test_unit(self):\n"
            "        mark = pathlib.Path(__file__).with_name('ran')\n"
            "        first = not mark.exists()\n"
            "        mark.write_text('x')\n"
            "        self.assertFalse(first)\n"         # fails the first run only: flaky
            "    def test_hard(self):\n"
            "        self.assertEqual(1, 2)\n", encoding="utf-8")
        (repo / "pkg" / "ran").write_text("x", encoding="utf-8")      # CI was the first run
        bad += ["a flaky test called REAL"] * (rerun(repo, "unittest", "pkg.test_b.Case.test_unit") != "PASSES")
        bad += ["a real failure passed"] * (rerun(repo, "unittest", "pkg.test_b.Case.test_hard") != "REAL")
        bad += ["a test not here was rerun"] * (rerun(repo, "unittest", "gone.test_c.Case.test_gone") != "MISSING")
        (repo / "tests").mkdir()
        (repo / "tests" / "test_a.py").write_text("def test_real():\n    assert False\n\ndef test_flaky():\n    assert True\n",
                                                  encoding="utf-8")
        bad += ["pytest real not REAL"] * (rerun(repo, "pytest", "tests/test_a.py::test_real") != "REAL")
        bad += ["pytest pass not PASSES"] * (rerun(repo, "pytest", "tests/test_a.py::test_flaky") != "PASSES")
        (repo / "ci.log").write_text(log, encoding="utf-8")
        code = main([str(repo / "ci.log"), "--repo", str(repo), "--dry-run"])
        bad += ["a dry run with failures exited 0"] * (code != 1)
    # 2026-12-24: a test found with `discover -s tests` was called MISSING, a name was cut at a space, colour hid a line
    log = ("FAILED tests/a.py::t[big mail] - assert 1 == 2\n\x1b[31mFAILED\x1b[0m tests/a.py::t[big bill]\n"
           "ERROR tests/test_x.py - ImportError: no\nERROR: test_store (unittest.loader._FailedTest.test_store)\n")
    want = [("pytest", "tests/a.py::t[big mail]"), ("pytest", "tests/a.py::t[big bill]"), ("pytest", "tests/test_x.py"), ("unittest", "test_store")]
    bad += [f"parsed {failures(log)}"] * (failures(log) != want)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "tests").mkdir()
        (repo / "tests" / "test_s.py").write_text("import os, unittest\nclass S(unittest.TestCase):\n    def test_ok(self): assert os.path.isdir('tests')\n"
                                                  "    def test_no(self): self.fail()\n", encoding="utf-8")
        got = [rerun(repo, "unittest", t) for t in ("test_s.S.test_ok", "test_s.S.test_no", "test_s", "test_q.S.test_ok")]
        bad += [f"unittest under tests/: {got}"] * (got != ["PASSES", "REAL", "REAL", "MISSING"])
    for item in bad:
        print("  " + item)
    print("rerun_ci FAILED" if bad else "rerun_ci OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
