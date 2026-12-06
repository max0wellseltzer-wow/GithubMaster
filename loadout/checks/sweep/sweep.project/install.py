"""Install the stray-file check (stray_check.py): no new file outside the layout when a session ends.

    python <GithubMaster>/loadout/checks/sweep/sweep.project/install.py <repo>

Needs layout.project installed first: the sweep is its guard's, and without it would sweep nothing.
Adds one line to config/checks.txt (and the gate, if it is not there). Safe to run again.

On a workspace set up before checks were a kind, it retires the old Stop hook (stop_check.py): the
commands that file carried move to config/checks.txt, then the file and its hook are removed.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402

OLD = ".claude/hooks/stop_check.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    gate = settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py")
    gate.add(repo, HERE / "stray_check.py", "sweep.project", needs=("session_guard.py", "layout.project"))
    if (repo / OLD).is_file():
        line = re.search(r"^CHECKS: list\[str\] = (\[.*\])", (repo / OLD).read_text(encoding="utf-8"), re.M)
        gate.install(repo, json.loads(line.group(1)) if line else [], by="sweep.project, carried from stop_check.py")
        (repo / OLD).unlink()
        settings_merge.unhook(repo, "stop_check.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sweep.project installed")
