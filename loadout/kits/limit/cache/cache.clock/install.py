"""cache.clock: finds dates, times, pids and uuids that a SessionStart hook prints into the start.

    python <GithubMaster>/loadout/kits/limit/cache/cache.clock/install.py <repo>

Plain piece: copies cache_clock.py, the helpers it imports and kits/hookkit.py to .claude/hooks/. No hook, no
setting: run it by hand (`python .claude/hooks/cache_clock.py ...`). Cost every session: 0 at start. Measured: not measured.
Stacks on anything. Safe to run again. `install.py --selftest` runs the script's selftest.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.place(HERE, repo, "cache_clock.py")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "cache_clock.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.clock installed")
