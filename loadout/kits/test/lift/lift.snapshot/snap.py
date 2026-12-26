"""snap: saves which tests pass, then shows what stopped passing or went missing since the save.

    python snap.py save            runs the tests and keeps pass/fail per node in the git folder
    python snap.py diff            runs the tests now; prints newly failing and newly missing nodes; exit 1 if any,
                                   2 when nothing was saved
    python snap.py --selftest

Card 295 (test/lift; bred from lift.marks x falsifier-view, grafting: marks tags a point, the child stores the passing
set there and lists the tests that passed then and fail now). It asks: what stopped passing since the mark? The result
lines come from pytest -rA ('PASSED node', 'FAILED node', 'ERROR node'). A node that was PASSED at save and is absent now
is reported MISSING, never as passing. The snapshot lives in the git folder (never tracked). Run on demand; no hook.
Cost every session: 0 at start; one pytest run per save or diff. Measured: not measured. The card's kill test (a seeded
regression is listed; git stash gives the same answer cheaper, which is not checked here) has not been run.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

RUNNER = [sys.executable, "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider"]
RESULT = re.compile(r"^(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS) (\S+?\[.*?\](?= - |$)|.+?)(?: - .*)?$", re.M)    # up to ' - ' or the line's end
STATE = "lift-snap.json"


def results(top: Path, runner: list = RUNNER) -> dict:
    """{node: PASSED | FAILED | ERROR | ...} for one run of the tests in top."""
    done = subprocess.run(runner, cwd=str(top), capture_output=True, text=True, timeout=900)
    return {node: word for word, node in RESULT.findall(done.stdout)}


def compare(saved: dict, now: dict) -> tuple:
    """(newly failing, newly missing): passing at the save, and failing now or absent now."""
    failing = sorted(n for n, word in now.items() if word != "PASSED" and saved.get(n) == "PASSED")
    missing = sorted(n for n, word in saved.items() if word == "PASSED" and n not in now)
    return failing, missing


def selftest() -> int:
    import tempfile
    top = Path(tempfile.mkdtemp(prefix="snap-test-"))
    fake = [sys.executable, "-S", "-c", "import pathlib; print(pathlib.Path('res.txt').read_text())"]
    (top / "res.txt").write_text("PASSED t/test_a.py::a\nPASSED t/test_b.py::b\nPASSED t/test_c.py::c\n", encoding="utf-8")
    kit.save(top, STATE, results(top, fake))
    (top / "res.txt").write_text("FAILED t/test_a.py::a\nPASSED t/test_b.py::b\n", encoding="utf-8")
    failing, missing = compare(kit.load(top, STATE, {}), results(top, fake))
    bad = []
    bad += ["newly failing not listed"] * (failing != ["t/test_a.py::a"])
    bad += ["removed test not listed as missing"] * (missing != ["t/test_c.py::c"])
    bad += ["removed test counted as passing"] * ("t/test_c.py::c" in results(top, fake))
    # main(): save, diff (exit 1 with FAILING / MISSING lines, 0 when clean) and usage (exit 2), in a git sandbox with
    # the fake runner (mutantsGHM 2026-12-14: main was never run, 39 of 57 mutants lived).
    import contextlib
    import io
    import os
    repo, here, saved = kit.sandbox(), os.getcwd(), RUNNER[:]
    RUNNER[:] = fake
    steps = (("PASSED t/a.py::a\nPASSED t/b.py::b\nPASSED t/c.py::c\n", ["save"], 0, "saved 3 nodes\n"),
             ("FAILED t/a.py::a\nPASSED t/b.py::b\n", ["diff"], 1, "FAILING t/a.py::a\nMISSING t/c.py::c\n"),
             ("PASSED t/a.py::a\nPASSED t/b.py::b\nPASSED t/c.py::c\n", ["diff"], 0, ""),
             ("PASSED t/a.py::a\nPASSED t/b.py::b\n", ["diff"], 1, "MISSING t/c.py::c\n"),
             ("", [], 2, "python snap.py save"), ("", ["load"], 2, "python snap.py save"))
    try:
        os.chdir(repo)
        for res, argv, want, says in steps:
            (repo / "res.txt").write_text(res, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = main(argv)
            ok = out.getvalue() == says if argv[:1] in (["save"], ["diff"]) else says in out.getvalue()
            bad += [f"main {argv} exit {code} printed {out.getvalue()!r}"] * (code != want or not ok)
        # 2026-12-24: with nothing saved, diff was silent and exit 0; two names cut at a space were stored as one
        (repo / "res.txt").write_text("PASSED t/a.py::p[big mail]\nPASSED t/a.py::p[big bill]\nPASSED t/a.py::p[a - b]\n", encoding="utf-8")
        main(["save"])
        (repo / "res.txt").write_text("FAILED t/a.py::p[big mail] - assert 1 == 2\nPASSED t/a.py::p[big bill]\nPASSED t/a.py::p[a - b]\n", encoding="utf-8")
        for argv, says in ((["diff"], "FAILING t/a.py::p[big mail]\n"), (["save"], "saved 3 nodes\n")):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                main(argv)
            bad += [f"names with a space, {argv}: {out.getvalue()!r}"] * (out.getvalue() != says)
        os.chdir(kit.sandbox())
        Path("res.txt").write_text("PASSED t/a.py::a\n", encoding="utf-8")
        for argv, res in ((["diff"], "PASSED t/a.py::a\n"), (["save"], "")):
            Path("res.txt").write_text(res, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = main(argv)
            bad += [f"nothing to compare or keep, {argv}: exit {code}, {out.getvalue()!r}"] * (code != 2 or "nothing saved" not in out.getvalue())
    finally:
        RUNNER[:] = saved
        os.chdir(here)
    return kit.report("LIFT.SNAPSHOT", bad)


def main(argv: list) -> int:
    top = kit.root({"cwd": str(Path.cwd())})
    if argv[:1] == ["save"]:
        nodes = results(top)
        if not nodes:
            print("pytest named no test here: nothing saved")
            return 2
        kit.save(top, STATE, nodes)
        print(f"saved {len(kit.load(top, STATE, {}))} nodes")
        return 0
    if argv[:1] == ["diff"]:
        saved = kit.load(top, STATE, {})
        if not saved:
            print("nothing saved to compare with: run `snap.py save` while the tests still pass")
            return 2
        failing, missing = compare(saved, results(top))
        for node in failing:
            print("FAILING " + node)
        for node in missing:
            print("MISSING " + node)
        return 1 if failing or missing else 0
    print(__doc__.split("\n\n")[1].strip())
    return 2


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
