"""Install the dusk.exitkind hook (dusk_exitkind.py): writes a handoff sized by how the session ended.

    python <GithubMaster>/loadout/checks/dusk/dusk.exitkind/install.py <repo>

Copies dusk_exitkind.py and hookkit.py to <repo>/.claude/hooks/ and wires it to SessionEnd. Never blocks the session.
Its selftest is the proof: python -S -B dusk_exitkind.py --selftest. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dusk_exitkind.py", {'SessionEnd': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dusk.exitkind installed")
