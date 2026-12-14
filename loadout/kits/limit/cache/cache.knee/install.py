"""cache.knee: Finds the start size past which the cache-read figure falls below half its best, from the proof log.

Card 158, bred from cache.price x lagrange-points (pollination). Why: a start file that grows past the knee costs more
than the cache saves; the proof log has the numbers, nothing reads them yet. Evidence: none yet; the card's dies-if is
the test. Cost every session: 0 bytes at start; a script that runs only when asked; nothing is printed at start.
Core only: the knee is on cache reads, not on cost per right answer (the log holds no right answers). Measured: not measured.

    python -B install.py <repo>             copies cache_knee.py to .claude/hooks/
    python -B install.py --selftest         must print OK and exit 0
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "cache_knee.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "cache_knee.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "cache_knee.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("cache.knee FAILED" if bad else "cache.knee OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.knee installed")
