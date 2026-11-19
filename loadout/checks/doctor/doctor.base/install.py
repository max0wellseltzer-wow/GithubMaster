"""Install the doctor at session start: a workspace says for itself when one of its pieces is not working.

    python <GithubMaster>/loadout/checks/doctor/doctor.base/install.py <repo>

One SessionStart hook that runs loadout/doctorGHM.py --start on the workspace. It prints nothing while every
piece is present, current and running, so it costs a session no context then; a fault is one line each
(what the lines mean: the docstring of loadout/doctorGHM.py), told to one session and not again to the next
ones until a day has passed. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the doctor where GithubMaster keeps it, at the path this
installer was run from, because the doctor compares the workspace with GithubMaster and is nothing without it.
Stacks on anything. On GithubMaster itself it is installed the same way.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = f'python -B "{(G / "doctorGHM.py").as_posix()}" --start "$CLAUDE_PROJECT_DIR"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.unhook(repo, "stacks/doctorGHM.py")      # its own hook from before the doctor moved to loadout/
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("doctor.base installed")
