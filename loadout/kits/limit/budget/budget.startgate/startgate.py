"""budget.startgate: Fail a commit when a preset's start bytes exceed the budget in its json.

    python .claude/hooks/startgate.py [PRESET ...]      exit 1 when a preset is over its `start_bytes`; 2 with no bench
    python startgate.py --selftest

Why: card 011 (bred from ticket 16 item 6 and round 1's lead: the ten cheapest entries had the smallest starts).
A preset that grows past its budget costs every session. The bench's `--startgate` applies each preset to a
throwaway repo, measures what its own files put in front of a session (hooks, skills, rules, CLAUDE.md) and sets it
against the `start_bytes` its json names; this front door runs it and passes the exit code through, so a check line
can hold it. A preset under budget, or with none, never fails. install.py prints the line for config/checks.txt
(Max adds it) and does not write that file.
Builds the core only: it measures nothing itself, and a start-size that stops predicting cost on long tasks is not
tested here.
Cost every session: 0 at start. Seconds at commit.
Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path


def gate(presets: list[str], here: Path) -> int:
    bench = next((d / "workshop" / "bench" / "benchGHM.py" for d in [here, *here.parents]
                  if (d / "workshop" / "bench" / "benchGHM.py").is_file()), None)
    if bench is None:
        print("REFUSED: no workshop/bench/benchGHM.py above here")
        return 2
    return subprocess.run([sys.executable, "-B", str(bench), "--startgate", *presets]).returncode


def selftest() -> int:
    tmp, bad = Path(tempfile.mkdtemp()), []
    bad += ["ran with no bench"] * (gate([], tmp) != 2)
    (tmp / "workshop" / "bench").mkdir(parents=True)
    (tmp / "workshop" / "bench" / "benchGHM.py").write_text("import sys\nsys.exit(1 if 'over' in sys.argv else 3 if 'three' in sys.argv else 0)\n")
    bad += ["an in-budget preset failed"] * (gate(["fine"], tmp) != 0)
    bad += ["an over-budget preset passed"] * (gate(["over"], tmp) != 1)
    bad += ["exit code 3 was collapsed"] * (gate(["three"], tmp) != 3)
    sub = tmp / "a" / "b"
    sub.mkdir(parents=True)
    bad += ["parents search failed from a subdirectory"] * (gate(["three"], sub) != 3)
    me = [sys.executable, "-B", str(Path(__file__).resolve())]
    bad += ["exit code lost through the command line"] * (subprocess.run([*me, "over"], cwd=tmp, capture_output=True).returncode != 1)
    bad += ["exit 3 lost from a subdirectory"] * (subprocess.run([*me, "three"], cwd=sub, capture_output=True).returncode != 3)
    print("\n".join("  " + b for b in bad))
    print("BUDGET STARTGATE FAILED" if bad else "BUDGET STARTGATE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else gate(sys.argv[1:], Path.cwd()))
