"""Install the conflict-marker check (conflict_markers.py): no merge-conflict marker left in a tracked file.

    python <GithubMaster>/loadout/checks/conflict/conflict.markers/install.py <repo>

Copies conflict_markers.py and kits/hookkit.py to .claude/hooks/ and adds one line to config/checks.txt (and
the gate, if it is not there). Stacks on anything. Safe to run again.
test_conflict_markers.py stays here: its cases are run by conflict_markers.py --selftest in GithubMaster only.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "conflict_markers.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py").install(repo, ["python -S -B .claude/hooks/conflict_markers.py"], by="conflict.markers")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("conflict.markers installed")
