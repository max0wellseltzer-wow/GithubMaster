"""spore.pack: one JSON file carries a thread, a state file and listed files, each with its sha256 (card 245).

    python -B <GithubMaster>/loadout/kits/remember/spore/spore.pack/install.py <repo>

Copies spore_pack.py to .claude/hooks/ and changes no setting: a person runs it to write or restore a pack. Its own
--selftest is the proof. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "spore_pack.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spore.pack installed")
