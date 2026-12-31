"""cache.hookbytes: Adds up the bytes each hook injects into a session transcript, split into stable and changing.

Card 159, bred from cache.probe x budget.meter (heterosis). Why: the cache card cannot say which hook's text changes
between runs, so a stable hook and a changing one cost the same to a session until someone adds up the bytes. Evidence:
none yet; the card's dies-if is the test. Cost every session: 0 bytes at start; a script that runs only when asked.
Core only: the hook name is read from the row when it has one; totals are checked by hand. Measured: not measured.

    python -B install.py <repo>             copies cache_hookbytes.py to .claude/hooks/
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
    settings_merge.place(HERE, Path(repo), "cache_hookbytes.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", Path(repo), "hookkit.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "cache_hookbytes.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "cache_hookbytes.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("cache.hookbytes FAILED" if bad else "cache.hookbytes OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.hookbytes installed")
