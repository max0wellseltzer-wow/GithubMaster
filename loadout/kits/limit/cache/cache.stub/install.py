"""cache.stub: Moves the long sections of a start file into docs/ and leaves a one-line pointer in their place.

Card 160, bred from cache.startfile x reads.outline (graft). Why: a start file's long section costs every session its
bytes whether or not the section is needed; a pointer costs about 100 bytes. Evidence: none yet; the card's dies-if is
the test. Cost every session: saves the moved sections' bytes at start, a pointer costs about 100 bytes each; nothing
runs at start. Dry run unless --apply. Core only: level-2 headings only. Measured: not measured.

    python -B install.py <repo>             copies cache_stub.py to .claude/hooks/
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
    settings_merge.place(HERE, Path(repo), "cache_stub.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "cache_stub.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "cache_stub.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("cache.stub FAILED" if bad else "cache.stub OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.stub installed")
