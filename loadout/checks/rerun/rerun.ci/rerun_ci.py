"""rerun_ci.py: reads a CI failure log, reruns each failed test once here, and labels it REAL or FLAKY.

    python -B rerun_ci.py <log file> [--repo <folder>] [--dry-run]
    gh run view <run id> --log-failed > ci.log && python -B rerun_ci.py ci.log     (the log is fetched by you)
    python -B rerun_ci.py --selftest

Idea #49 (2026-12-18): CI red on a PR, and the first move was a fix; rerun.pair already tells a flaky local failure
from a real one by one repeat (its rerun_one). This takes the failures from a CI log instead of pytest's cache:
pytest lines (`FAILED a/b.py::test_x - ...`, `a/b.py::test_x FAILED`) and unittest lines (`FAIL: test_x
(pkg.mod.Case.test_x)`, `ERROR: ...`); GitHub's timestamp prefix is stripped. Each is rerun once in --repo (default:
here): pass = FLAKY, fail again = REAL. A test that is not here (another branch) is MISSING. Offline: it reads a file
and runs tests, nothing else. --dry-run names the tests and runs none.
Exit 0 when every failure is FLAKY (or none found), 1 when any is REAL or MISSING (fix those first) or on a
--dry-run that found failures (not judged yet).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

STAMP = re.compile(r"^(?:[\w .-]*\t)*\d{4}-\d\d-\d\dT[\d:.]+Z\s")      # gh's "job\tstep\t2026-...Z " prefix
PYTEST = [re.compile(r"^FAILED\s+(\S+::\S+)"), re.compile(r"^(\S+\.py::\S+)\s+FAILED\b"),
          re.compile(r"^ERROR\s+(\S+::\S+)")]
UNIT = re.compile(r"^(?:FAIL|ERROR):\s+(\w+)\s+\(([\w.]+)\)")


def failures(log: str) -> list[tuple[str, str]]:
    """[(kind, test id)] in the order the log names them, each once. kind: pytest or unittest."""
    found = []
    for raw in log.splitlines():
        line = STAMP.sub("", raw).strip()
        for pattern in PYTEST:
            hit = pattern.match(line)
            if hit:
                found.append(("pytest", hit.group(1)))
                break
        else:
            hit = UNIT.match(line)
            if hit:
                name, where = hit.groups()
                found.append(("unittest", where if where.endswith("." + name) else f"{where}.{name}"))
    return list(dict.fromkeys(found))


def present(repo: Path, kind: str, test: str) -> bool:
    if kind == "pytest":
        return (repo / test.split("::", 1)[0]).is_file()
    parts = test.split(".")
    return any((repo / Path(*parts[:n])).with_suffix(".py").is_file() for n in range(1, len(parts)))


def rerun(repo: Path, kind: str, test: str) -> str:
    if not present(repo, kind, test):
        return "MISSING"
    argv = ([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test] if kind == "pytest" else
            [sys.executable, "-B", "-m", "unittest", test])
    try:
        done = subprocess.run(argv, cwd=str(repo), capture_output=True, timeout=600)
    except subprocess.TimeoutExpired:
        return "REAL"
    return "FLAKY" if done.returncode == 0 else "REAL"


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
    flaky = sum(m == "FLAKY" for m in marks.values())
    print(f"RERUN.CI: {real} REAL or MISSING, {flaky} FLAKY of {len(found)}" +
          (": fix the REAL ones; rerun CI for the FLAKY ones" if real and flaky else ""))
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
        bad += ["a flaky test called REAL"] * (rerun(repo, "unittest", "pkg.test_b.Case.test_unit") != "FLAKY")
        bad += ["a real failure called FLAKY"] * (rerun(repo, "unittest", "pkg.test_b.Case.test_hard") != "REAL")
        bad += ["a test not here was rerun"] * (rerun(repo, "unittest", "gone.test_c.Case.test_gone") != "MISSING")
        (repo / "tests").mkdir()
        (repo / "tests" / "test_a.py").write_text("def test_real():\n    assert False\n\ndef test_flaky():\n    assert True\n",
                                                  encoding="utf-8")
        bad += ["pytest real not REAL"] * (rerun(repo, "pytest", "tests/test_a.py::test_real") != "REAL")
        bad += ["pytest pass not FLAKY"] * (rerun(repo, "pytest", "tests/test_a.py::test_flaky") != "FLAKY")
        (repo / "ci.log").write_text(log, encoding="utf-8")
        code = main([str(repo / "ci.log"), "--repo", str(repo), "--dry-run"])
        bad += ["a dry run with failures exited 0"] * (code != 1)
    for item in bad:
        print("  " + item)
    print("rerun_ci FAILED" if bad else "rerun_ci OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
