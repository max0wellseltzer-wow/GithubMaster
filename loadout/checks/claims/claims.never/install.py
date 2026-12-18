"""claims.never: Card 108, bred from `limits-claim-vs-test-evidence` x `claims.tests` (mediant). `python .claude/hooks/never.py DOC TESTDIR` prints the absolute-word lines with no test sharing two nouns.

    python -B install.py <repo>          copies never.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

an absolute line in a doc with no test behind it is an unchecked promise.
Why: NEVER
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
    return settings_merge.place(HERE, repo, "never.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        tool = install(repo)
        install(repo)
    except SystemExit as stop:
        print(f"install refused: {stop}")
        return 1
    bad += ["never.py not copied"] * (not tool.is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(tool), "--selftest"], capture_output=True, text=True)
    bad += ["never selftest failed"] * (done.returncode != 0 or " OK" not in done.stdout)
    for item in bad:
        print("  " + item)
    print("claims.never FAILED" if bad else "claims.never OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.never installed")
