"""ledger.armer: Feed a saver's hook one planted waste and one quiet transcript; report BREACHED if it acts on the quiet one.

    python .claude/hooks/armer.py <piece>          e.g. trim.pointer; exit 0 only when the bench calls it ARMED
    python armer.py --selftest

Why: card 004 (bred from the far parent `armer` and the EVO harness rule 3(e): run on pure noise, and if noise wins
fix the gate). A saver that acts on a quiet case saves nothing and costs; one that ignores the waste is blind. The
planting and the counting are benchGHM.py --armer (a waste of the kind the piece claims to fix, and a quiet case);
this front door runs it, picks the piece's line and exits 0 for ARMED only, 1 for BREACHED, BLIND, NOT WIRED or a
piece with no case, 2 with no bench above the folder. No model.
Builds the core only: it plants nothing of its own, and adds no case for the 115 installers the bench has none for.
Cost every session: 0 at start, 0 hooks. Minutes a run (the bench installs each saver).
Measured: not measured.
"""

import subprocess
import sys
from pathlib import Path


def verdict(piece: str, out: str) -> tuple[int, str]:
    line = next((x for x in out.splitlines() if x.split()[:1] == [piece]), "")
    if not line:
        return 1, f"{piece}: no case in the bench: nothing says it fires or holds its fire"
    return (0 if " ARMED" in line and "BREACHED" not in line else 1), line


def main(piece: str, here: Path) -> int:
    bench = next((d / "workshop" / "bench" / "benchGHM.py" for d in [here, *here.parents]
                  if (d / "workshop" / "bench" / "benchGHM.py").is_file()), None)
    if bench is None:
        print("REFUSED: no workshop/bench/benchGHM.py above here")
        return 2
    code, line = verdict(piece, subprocess.run([sys.executable, "-B", str(bench), "--armer"], capture_output=True, text=True).stdout)
    print(line)
    return code


def selftest() -> int:
    import tempfile                              # the selftest's alone: a run does not pay its import
    table = "trim.pointer    ARMED: acted on 1 of 1 planted wastes, quiet on 2 of 2\n" \
            "eager.saver    BREACHED: acted on the quiet case\n" "17 savers have a case"
    bad = [f"armed saver failed: {verdict('trim.pointer', table)}"] * (verdict("trim.pointer", table)[0] != 0)
    bad += ["a breached saver passed"] * (verdict("eager.saver", table)[0] != 1)
    bad += ["a saver with no case passed"] * (verdict("nothing.here", table)[0] != 1)
    bad += ["ran with no bench"] * (main("x", Path(tempfile.mkdtemp())) != 2)
    tmp = Path(tempfile.mkdtemp())
    me = [sys.executable, "-B", str(Path(__file__).resolve())]
    cli = lambda *w: subprocess.run([*me, *w], cwd=tmp, capture_output=True, text=True)  # noqa: E731
    gone = cli("trim.pointer")
    bad += [f"no bench: {gone.returncode} {gone.stdout!r}"] * (gone.returncode != 2 or gone.stdout.strip() != "REFUSED: no workshop/bench/benchGHM.py above here")
    (tmp / "workshop" / "bench").mkdir(parents=True)
    (tmp / "workshop" / "bench" / "benchGHM.py").write_text("import sys\nassert sys.argv[1:] == ['--armer']\nprint(%r)\n" % table)
    for name, code in (("trim.pointer", 0), ("eager.saver", 1), ("nothing.here", 1)):
        got = cli(name)
        said = got.stdout.strip()
        bad += [f"{name}: exit {got.returncode}, said {said!r}"] * (got.returncode != code or not said.startswith(name) or
                                                                  (name == "nothing.here") != ("no case in the bench" in said))
    nothing = cli()
    bad += [f"no piece named: exit {nothing.returncode}"] * (nothing.returncode != 2 or "armer.py <piece>" not in nothing.stdout)
    print("\n".join("  " + b for b in bad))
    print("LEDGER ARMER FAILED" if bad else "LEDGER ARMER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1], Path.cwd()) if len(sys.argv) == 2 else print(__doc__.split("\n\n")[1]) or 2)
