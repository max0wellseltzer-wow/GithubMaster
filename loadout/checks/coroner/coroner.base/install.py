"""Install the coroner at session start: a new session is told how the last one here died, once.

    python <GithubMaster>/loadout/checks/coroner/coroner.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/coronerGHM.py --start on the workspace. It acts on a fresh start only
(not resume, compact or clear), reads the previous session's transcript and prints a line for each cause of death
(cut off mid-action, a usage limit, failing calls, a question left unanswered, edits left uncommitted), each with
a needle. A session that ended cleanly costs nothing: it prints nothing. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the coroner where GithubMaster keeps it. Stacks on anything.
Cost per session: 0 bytes after a clean end; not measured beyond that.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "coronerGHM.py")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(subprocess.run([sys.executable, "-B", str(G / "coronerGHM.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("coroner.base installed")
