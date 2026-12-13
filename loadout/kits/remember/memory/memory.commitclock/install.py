"""memory.commitclock: Stamps fact lines with born and ended commits taken from the repo history.

Card 075, bred from the commit-clock memory child (prior art mnemonic, Graphiti). Why: dates alone do not say which
commit a fact held at. Adds clock.py: `stamp` gives each fact line ` | born <HEAD>`, `end FILE N [COMMIT]` adds `ended`,
`check` and `at FILE COMMIT` read them back by ancestry. A commit that does not exist is refused. Card 071's 20-question
comparison with dates is not run. Cost every session: a few characters a line; 0 at start, no hook wired.
Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "clock.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "clock.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "clock.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("memory.commitclock FAILED" if bad else "memory.commitclock OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.commitclock installed")
