"""Install the duplicate check (dupes_check.py): a session cannot end with something new that exists twice.

    python C:/GithubMaster/loadout/checks/dupes/dupes.clones/install.py <repo> [--all]

Needs dupes.graph installed first: the check uses its names, its rules and its allowed list. Adds one line
to config/checks.txt (and the gate, if it is not there). --all makes that line hold the whole repo clean,
old twins included; without it only what is new since the last commit counts. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

if __name__ == "__main__":
    settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py").add(
        Path(sys.argv[1]), HERE / "dupes_check.py", "dupes.clones", "--all" if "--all" in sys.argv else "",
        ("dupes_guard.py", "dupes.graph"))
    print("dupes.clones installed")
