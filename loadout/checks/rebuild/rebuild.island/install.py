"""Install the island check (island_check.py): new code that uses nothing the repo had is reported as a rebuild.

    python C:/GithubMaster/loadout/checks/rebuild/rebuild.island/install.py <repo> [--strict]

Needs dupes.graph installed first: the check uses its file walk, its names and its allowed list. Adds one
line to config/checks.txt (and the gate, if it is not there). Without --strict an island is reported once
and the session may then end; with it the check fails until the island is joined, deleted or allowed,
which is what a repo with a pre-commit gate wants. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

if __name__ == "__main__":
    settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py").add(
        Path(sys.argv[1]), HERE / "island_check.py", "rebuild.island", "--strict" if "--strict" in sys.argv else "",
        ("dupes_guard.py", "dupes.graph"))
    print("rebuild.island installed")
