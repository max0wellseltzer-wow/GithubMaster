"""cache.rerun: runs each allowed SessionStart hook twice and names those whose output differs.

    python <GithubMaster>/loadout/kits/limit/cache/cache.rerun/install.py <repo>

Plain piece: copies cache_rerun.py, the helpers it imports and kits/hookkit.py to .claude/hooks/. No hook, no
setting: run it by hand (`python .claude/hooks/cache_rerun.py ...`). Cost every session: 0 at start. Measured: not measured.
Stacks on anything. Safe to run again. `install.py --selftest` runs the script's selftest.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "cache.clock", repo, "cache_clock.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.place(HERE, repo, "cache_rerun.py")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "cache_rerun.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.rerun installed")
