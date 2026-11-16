"""Install the judge (judge_check.py): a small model says whether a new code file redoes an existing one.

    python C:/GithubMaster/loadout/checks/rebuild/rebuild.judge/install.py <repo>

Needs dupes.graph installed first: the check uses its file walk, its names and its allowed list. Adds one
line to config/checks.txt (and the gate, if it is not there). Safe to run again.
It spends tokens (one small call when a session ends with new code files), so no start installs it:
what it costs and why nothing cheaper works is in judge_check.py's docstring.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

if __name__ == "__main__":
    settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py").add(
        Path(sys.argv[1]), HERE / "judge_check.py", "rebuild.judge", needs=("dupes_guard.py", "dupes.graph"))
    print("rebuild.judge installed")
