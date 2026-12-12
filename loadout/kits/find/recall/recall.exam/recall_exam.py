"""recall.exam: Call WIN, LOSS or TIE between two recall arms by a paired sign test on frozen questions.

    python .claude/hooks/recall_exam.py ARM OTHER [--model M]     exit 0 for WIN, LOSS or TIE; 1 when it cannot say
    python recall_exam.py --selftest

Why: card 005 (bred from F12, most headlines of the map contest were ties, and the corpus-triage-spark rule 3,
recompute: the author's numbers are hypotheses). The frozen questions are a sheet the piece's author did not
write; each arm sits it blind through benchGHM.py --exam (costs tokens, printed there, and appends rows to
usage.txt); the verdict is benchGHM.py --paired: an exact sign test over the questions that parted the arms.
This front door runs --paired on those rows and prints its first line. A tie is the answer when the arms split
evenly or never differ.
Builds the core only: it does not run the exam itself (run --exam --arm ARM, once per arm) and has no sheet of its
own; the 20-of-20 identical-arms floor is covered by the bench's paired() on identical rows, shown in its selftest.
Cost every session: 0 at start. Model calls only when the exam is run, and the bench prints their cost.
Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path


def judge(arm: str, other: str, extra: list[str], here: Path) -> int:
    bench = next((d / "workshop" / "bench" / "benchGHM.py" for d in [here, *here.parents]
                  if (d / "workshop" / "bench" / "benchGHM.py").is_file()), None)
    if bench is None:
        print("REFUSED: no workshop/bench/benchGHM.py above here")
        return 2
    done = subprocess.run([sys.executable, "-B", str(bench), "--paired", arm, other, *extra], capture_output=True, text=True)
    print(done.stdout.strip() or done.stderr.strip()[-300:])
    return 0 if done.stdout[:3] in ("WIN", "LOS", "TIE") else 1


def selftest() -> int:
    tmp, bad = Path(tempfile.mkdtemp()), []
    bad += ["ran with no bench"] * (judge("a", "b", [], tmp) != 2)
    (tmp / "workshop" / "bench").mkdir(parents=True)
    stub = tmp / "workshop" / "bench" / "benchGHM.py"
    for words, want in (("TIE 0 of 0", 0), ("WIN 5 to 0", 0), ("no rows for arm a", 1)):
        stub.write_text(f"print({words!r})\n")
        got = judge("a", "b", [], tmp)
        bad += [f"{words!r} gave exit {got}, wanted {want}"] * (got != want)
    stub.write_text("import sys\nprint('TIE' if sys.argv[-2:] == ['--model', 'm'] else 'bad')\n")
    bad += ["--model not passed on"] * (judge("a", "b", ["--model", "m"], tmp) != 0)
    print("\n".join("  " + b for b in bad))
    print("RECALL EXAM FAILED" if bad else "RECALL EXAM OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(selftest() if a == ["--selftest"] else judge(a[0], a[1], a[2:], Path.cwd()) if len(a) >= 2 else print(__doc__.split("\n\n")[1]) or 2)
