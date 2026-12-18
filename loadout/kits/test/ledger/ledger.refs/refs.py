"""ledger.refs: Rerun every exam sheet's reference solution: must PASS on a clean copy and FAIL on the committed repo.

    python .claude/hooks/refs.py rerun [SHEET.toml ...]      default: every *-exam.toml under the folder
    python refs.py --selftest

Why: card 003 (bred from F6, a new preset that made a grade ambiguous, and F9, false passes). A grade that passes
on the committed repo, or fails with its reference solution, has no single right answer. The check itself is
benchGHM.py --refs (grades must fail as committed, pass with reference/<id>.patch); this is its front door: it
finds the bench above the working folder, runs it on the sheets and passes its exit code through (1 = a fault).
Max adds the line to config/checks.txt; install.py prints it and does not write that file.
Builds the core only: it adds no grading of its own; without the bench above it, it refuses (exit 2).
Cost every session: 0 at start. Seconds a sheet at commit time.
Measured: not measured. The replay of commit 114e610's ambiguity is the bench's own selftest, not rerun here.
"""

import subprocess
import sys
from pathlib import Path


def rerun(sheets: list[str], here: Path) -> int:
    bench = next((d / "workshop" / "bench" / "benchGHM.py" for d in [here, *here.parents]
                  if (d / "workshop" / "bench" / "benchGHM.py").is_file()), None)
    found = sheets or sorted(str(p) for p in here.glob("**/*-exam.toml"))
    if bench is None or not found:
        print("REFUSED: " + ("no workshop/bench/benchGHM.py above here" if bench is None else "no *-exam.toml sheet here"))
        return 2
    return subprocess.run([sys.executable, "-B", str(bench), "--refs", *found]).returncode


def selftest() -> int:
    import tempfile                              # the selftest's alone: a run does not pay its import
    bad, tmp = [], Path(tempfile.mkdtemp())
    me = [sys.executable, "-B", str(Path(__file__).resolve()), "rerun"]
    bad += ["ran with no bench"] * (subprocess.run(me, cwd=tmp, capture_output=True).returncode != 2)
    (tmp / "workshop" / "bench").mkdir(parents=True)
    (tmp / "workshop" / "bench" / "benchGHM.py").write_text("import sys\nprint(sys.argv[1:])\nsys.exit(1 if 'bad-exam.toml' in sys.argv[-1] else 0)\n")
    bad += ["ran with no sheet"] * (subprocess.run(me, cwd=tmp, capture_output=True).returncode != 2)
    (tmp / "ok-exam.toml").write_text("")
    good = subprocess.run(me, cwd=tmp, capture_output=True, text=True)
    bad += [f"a sound sheet was reported: {good.stdout}"] * (good.returncode != 0 or "--refs" not in good.stdout)
    (tmp / "bad-exam.toml").write_text("")
    bad += ["a faulty sheet exit code was lost"] * (subprocess.run([*me, str(tmp / "bad-exam.toml")], cwd=tmp, capture_output=True).returncode != 1)
    empty = Path(tempfile.mkdtemp())
    (empty / "workshop" / "bench").mkdir(parents=True)
    (empty / "workshop" / "bench" / "benchGHM.py").write_text("print('ran')\n")
    none = subprocess.run(me, cwd=empty, capture_output=True, text=True)
    bad += [f"no sheet: {none.stdout!r}"] * (none.stdout.strip() != "REFUSED: no *-exam.toml sheet here")
    lone = Path(tempfile.mkdtemp())
    (lone / "x-exam.toml").write_text("")
    nobench = subprocess.run(me, cwd=lone, capture_output=True, text=True)
    bad += [f"no bench: {nobench.returncode} {nobench.stdout!r}"] * (nobench.returncode != 2 or nobench.stdout.strip() != "REFUSED: no workshop/bench/benchGHM.py above here")
    bad += ["no verb: not a usage line and exit 2"] * (subprocess.run(me[:-1], capture_output=True, text=True).returncode != 2)
    print("\n".join("  " + b for b in bad))
    print("LEDGER REFS FAILED" if bad else "LEDGER REFS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    sys.exit(selftest() if args == ["--selftest"] else rerun(args[1:], Path.cwd()) if args[:1] == ["rerun"] else print(__doc__.split("\n\n")[1]) or 2)
