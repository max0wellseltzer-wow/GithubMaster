"""claims.label: Card 102, bred from `claim-status-labels` x `ledger.grades` (graft). `python .claude/hooks/label.py FILE [TRANSCRIPT]` tags each line with a number or a path and prints the lines. Core only: a script, no Stop hook; it refuses nothing.

    python -B install.py <repo>          copies label.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

a reader sees how each claim was known (ran, read, or not at all).
Why: LABEL
Cost every session: nothing at start, no hook; it runs only when asked.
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
    return settings_merge.place(HERE, repo, "label.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        tool = install(repo)
        install(repo)
    except SystemExit as stop:
        print(f"install refused: {stop}")
        return 1
    bad += ["label.py not copied"] * (not tool.is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(tool), "--selftest"], capture_output=True, text=True)
    bad += ["label selftest failed"] * (done.returncode != 0 or " OK" not in done.stdout)
    for item in bad:
        print("  " + item)
    print("claims.label FAILED" if bad else "claims.label OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.label installed")
