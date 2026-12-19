"""ledger.control: Mark a saving STALE when its bare rows are older than N days or from another sheet label.

    python .claude/hooks/control.py ARM OTHER [--model M]     the verdict of benchGHM.py --paired, STALE mark kept
    python .claude/hooks/control.py --rent                    the bench's --rent table, STALE marks kept
    python control.py --selftest

Why: card 010 (bred from the far parent `shadol` and TESTS.md [rule-round]). A saving measured against last week's
bare, or a bare from another sheet, is not a saving against today's. The rule (no run of one side within 7 days of
the other, or a control from another machine, prints STALE) is already in the bench's receipt; this front door
runs --paired or --rent on usage.txt, prints the bench's text unchanged, and says on a last line `control: STALE`
or `control: fresh`. Exit 0 whatever the mark: a verdict is never changed, only marked. 2 with no bench above.
Builds the core only: the rule and its N (7 days) stay in benchGHM.py; this adds no rule and no bare run.
Cost every session: 0 at start, 0 hooks. A bare run a round is the bench's own cost, printed there.
Measured: not measured.
"""

import subprocess
import sys
from pathlib import Path


def mark(args: list[str], here: Path) -> int:
    bench = next((d / "workshop" / "bench" / "benchGHM.py" for d in [here, *here.parents]
                  if (d / "workshop" / "bench" / "benchGHM.py").is_file()), None)
    if bench is None:
        print("REFUSED: no workshop/bench/benchGHM.py above here")
        return 2
    flags = ["--rent"] if args == ["--rent"] else ["--paired", *args]
    done = subprocess.run([sys.executable, "-B", str(bench), *flags], capture_output=True, text=True)
    print(done.stdout.rstrip() or done.stderr.strip()[-300:])
    print("control: " + ("STALE" if "STALE" in done.stdout else "fresh"))
    return 0 if done.stdout.strip() else 1


def selftest() -> int:
    import tempfile                              # the selftest's alone: a run does not pay its import
    tmp, bad = Path(tempfile.mkdtemp()), []
    bad += ["ran with no bench"] * (mark(["--rent"], tmp) != 2)
    stub = tmp / "workshop" / "bench"
    stub.mkdir(parents=True)
    for text, want in (("WIN 3 to 0 RECEIPT (STALE: no run within 7 days)", "STALE"), ("WIN 3 to 0", "fresh")):
        (stub / "benchGHM.py").write_text(f"print({text!r})\n")
        out = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "a", "b"], cwd=tmp, capture_output=True, text=True).stdout
        bad += [f"wanted {want}: {out!r}"] * (not out.startswith("WIN 3 to 0") or not out.rstrip().endswith("control: " + want))
    me = [sys.executable, "-B", str(Path(__file__).resolve())]
    (stub / "benchGHM.py").write_text("import sys\nprint(sys.argv[1:])\n")
    rent = subprocess.run([*me, "--rent"], cwd=tmp, capture_output=True, text=True)
    bad += [f"--rent: {rent.stdout!r}"] * (rent.returncode != 0 or not rent.stdout.startswith("['--rent']"))
    paired = subprocess.run([*me, "a", "b", "--model", "m"], cwd=tmp, capture_output=True, text=True)
    bad += [f"paired: {paired.stdout!r}"] * (not paired.stdout.startswith("['--paired', 'a', 'b', '--model', 'm']"))
    (stub / "benchGHM.py").write_text("import sys\nsys.stderr.write('boom')\n")
    mute = subprocess.run([*me, "a", "b"], cwd=tmp, capture_output=True, text=True)
    bad += [f"a bench with no verdict: exit {mute.returncode} {mute.stdout!r}"] * (mute.returncode != 1 or "boom" not in mute.stdout or "control: fresh" not in mute.stdout)
    nobench = subprocess.run([*me, "--rent"], cwd=Path(tempfile.mkdtemp()), capture_output=True, text=True)
    bad += [f"no bench: {nobench.returncode} {nobench.stdout!r}"] * (nobench.returncode != 2 or nobench.stdout.strip() != "REFUSED: no workshop/bench/benchGHM.py above here")
    bad += ["no arguments: not a usage line and exit 2"] * (subprocess.run(me, capture_output=True, text=True).returncode != 2)
    print("\n".join("  " + b for b in bad))
    print("LEDGER CONTROL FAILED" if bad else "LEDGER CONTROL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else mark(sys.argv[1:], Path.cwd()) if sys.argv[1:] else print(__doc__.split("\n\n")[1]) or 2)
