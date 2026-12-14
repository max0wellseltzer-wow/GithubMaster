"""handoff.hash: stamps each file a handoff names with a short hash, and lists the ones changed since.

    python -B <GithubMaster>/loadout/kits/remember/handoff/handoff.hash/install.py <repo>

Copies hash.py to .claude/hooks/. Run it by hand: python -S -B .claude/hooks/hash.py stamp|check HANDOFF.md. The
script's selftest is the proof: python -S -B hash.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "hash.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.hash installed")
