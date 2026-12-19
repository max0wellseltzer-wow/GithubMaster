"""budget.startgate: Fail a commit when a preset's start bytes exceed the budget in its json.

    python .claude/hooks/startgate.py [PRESET ...]      exit 1 when a preset is over its `start_bytes`; 2 with no bench
    python startgate.py --weight                         records CLAUDE.md bytes; prints a line when they grew over 10% in 7 runs
    python startgate.py --selftest

Why: card 011 (bred from ticket 16 item 6 and round 1's lead: the ten cheapest entries had the smallest starts).
A preset that grows past its budget costs every session. The bench's `--startgate` applies each preset to a
throwaway repo, measures what its own files put in front of a session (hooks, skills, rules, CLAUDE.md) and sets it
against the `start_bytes` its json names; this front door runs it and passes the exit code through, so a check line
can hold it. A preset under budget, or with none, never fails. install.py prints the line for config/checks.txt
(Max adds it) and does not write that file.
Builds the core only: it measures nothing itself, and a start-size that stops predicting cost on long tasks is not
tested here.
Carries the week-growth alarm from dusk.weight (folded 2026-12-18): --weight appends the bytes of CLAUDE.md and
.claude/CLAUDE.md to startgate-weight.csv in the git folder (never tracked), and prints a line when they grew more
than 10% over the last 7 rows; the call is per run, not per session. Exit 0 always.
Cost every session: 0 at start. Seconds at commit.
Measured: not measured.
"""

import datetime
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


def weight(top: Path, window: int = 7, growth: float = 0.10) -> str:
    """Appends today's CLAUDE.md bytes to a csv in the git folder; returns an alarm line when they grew over `growth`
    across the last `window` rows, else ''."""
    raw = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=top, capture_output=True, text=True).stdout.strip()
    if not raw:
        return ""
    now = sum((top / n).stat().st_size for n in ("CLAUDE.md", ".claude/CLAUDE.md") if (top / n).is_file())
    log = Path(raw) / "startgate-weight.csv"
    with log.open("a", encoding="utf-8") as out:
        out.write(f"{datetime.date.today().isoformat()},{now}\n")
    sizes = [int(x.split(",")[1]) for x in log.read_text(encoding="utf-8").splitlines() if x.count(",") == 1 and x.split(",")[1].isdigit()]
    if len(sizes) <= window or sizes[-1 - window] <= 0 or (now - sizes[-1 - window]) / sizes[-1 - window] <= growth:
        return ""
    then = sizes[-1 - window]
    return f"start load grew {(now - then) / then * 100:.0f}% over {window} runs: {now} bytes now, {then} then"


def selftest() -> int:
    tmp, bad = Path(tempfile.mkdtemp()), []
    bad += ["ran with no bench"] * (gate([], tmp) != 2)
    (tmp / "workshop" / "bench").mkdir(parents=True)
    (tmp / "workshop" / "bench" / "benchGHM.py").write_text("import sys\nsys.exit(1 if 'over' in sys.argv else 0)\n")
    bad += ["an in-budget preset failed"] * (gate(["fine"], tmp) != 0)
    bad += ["an over-budget preset passed"] * (gate(["over"], tmp) != 1)
    me = [sys.executable, "-B", str(Path(__file__).resolve())]
    bad += ["exit code lost through the command line"] * (subprocess.run([*me, "over"], cwd=tmp, capture_output=True).returncode != 1)
    git = lambda *a: subprocess.run(["git", *a], cwd=tmp, capture_output=True, text=True).stdout   # noqa: E731
    git("init", "-q")
    for size in (1000, 1000, 1000, 1000, 1000, 1000, 1000, 1100, 1300):
        (tmp / "CLAUDE.md").write_text("x" * size)
        said = weight(tmp)
    bad += [f"week growth not named: {said!r}"] * ("grew" not in said or "1300" not in said)
    flat = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=flat)
    (flat / "CLAUDE.md").write_text("x" * 1000)
    bad += ["spoke with no growth"] * any([weight(flat) for _ in range(9)])
    print("\n".join("  " + b for b in bad))
    print("BUDGET STARTGATE FAILED" if bad else "BUDGET STARTGATE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--weight"]:
        print(weight(Path.cwd()))
        sys.exit(0)
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else gate(sys.argv[1:], Path.cwd()))
