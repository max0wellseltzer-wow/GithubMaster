"""Install the somnologist at session start: a workspace says for itself what fell asleep in it.

    python <GithubMaster>/loadout/checks/somnologist/somnologist.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/somnologistGHM.py --start on the workspace. It finds worktrees idle for
days, registered worktrees whose folder is gone, merged branches, branches whose upstream is gone and leftover
folders under .claude/worktrees/, with one needle, a command, for each. It removes nothing and prints nothing while
nothing sleeps, so it costs a session no context then; a finding is one line, told to one session and not again
for a day. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the somnologist where GithubMaster keeps it. Stacks on
anything. Cost per session: 0 bytes while nothing sleeps; not measured beyond that.
"""

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402
import startproof  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "somnologistGHM.py")


def selftest() -> int:
    def asleep(repo, _home, _env):              # a branch merged long ago and kept
        subprocess.run(["git", "-C", str(repo), "branch", "old-merged"], check=True)
        log = repo / ".git" / "logs" / "refs" / "heads" / "old-merged"
        log.write_text(re.sub(r"> \d+ ", "> 1700000000 ", log.read_text(encoding="utf-8")), encoding="utf-8")
    return startproof.proof(G / "somnologistGHM.py", "old-merged", asleep)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("somnologist.base installed")
