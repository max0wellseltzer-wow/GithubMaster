"""ledger.tolerance: Feeds a ledger verify command 8 bad rows and prints which pass.

    python -B install.py <repo>          copies tolerance.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

`python .claude/hooks/tolerance.py "CMD"` writes 8 malformed rows (missing id, missing time, future date, bad
date, negative cost, text cost, empty arm, unknown verdict) one at a time to a temp file, runs `CMD <file>`, and
prints the rows the command accepted (exit 0). The real ledger is never touched. Card 107, bred from
`ledger-tolerance-audit` x `ledger.control` (crossover). Builds the core only: the row shape is a JSON line with
id, t, arm, verdict, usd; a ledger of another shape needs its own rows.
Why: a verify command that passes a bad row hides drift; a read of its code finds fewer than a run does.
Cost every session: nothing at start, no hook; one run when the ledger code changes.
Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, "tolerance.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        tool = install(repo)
        install(repo)
    except SystemExit as stop:
        print(f"install refused: {stop}")
        return 1
    bad += ["tolerance.py not copied"] * (not tool.is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(tool), "--selftest"], capture_output=True, text=True)
    bad += ["tolerance selftest failed"] * (done.returncode != 0 or "TOLERANCE OK" not in done.stdout)
    for item in bad:
        print("  " + item)
    print("ledger.tolerance FAILED" if bad else "ledger.tolerance OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.tolerance installed")
