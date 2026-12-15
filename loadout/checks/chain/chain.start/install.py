"""Install the buttons' start hook: a workspace's start buttons (`ghm chain on <name> <repo>`) are run at session start.

    python <GithubMaster>/loadout/checks/chain/chain.start/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/chainGHM.py --start on the workspace. It acts on a fresh start only (not
resume, compact or clear) and runs the buttons this PC's ~/.githubmaster/triggers.txt names for this workspace; only
a button that changes nothing can be one. A start where every button is ok costs nothing: it prints nothing.
Otherwise it prints the button's verdict and at most a few lines per step. A workspace with no trigger runs nothing.
It never blocks a session from starting. Nothing is copied into the workspace: the hook runs chainGHM where
GithubMaster keeps it. `ghm chain on` adds this piece itself. Stacks on anything.
Cost per session: 0 bytes when every button is ok; not measured beyond that.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "chainGHM.py")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(subprocess.run([sys.executable, "-B", str(G / "chainGHM.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("chain.start installed")
