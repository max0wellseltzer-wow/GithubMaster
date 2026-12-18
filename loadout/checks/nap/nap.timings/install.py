"""Install the nap.timings script (nap_timings.py): lists each hook's median ms and stdout bytes.

    python <GithubMaster>/loadout/checks/nap/nap.timings/install.py <repo>

Copies nap_timings.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B nap_timings.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "nap_timings.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", Path(repo), "hookkit.py")   # it reads hookkit.wired


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.timings installed")
