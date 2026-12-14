"""packet.merge: compares two state packets from parallel sessions: shared lines, one-sided lines, clashes.

    python -B <GithubMaster>/loadout/kits/remember/packet/packet.merge/install.py <repo>

Copies packet_merge.py to .claude/hooks/. Run it by hand: python -S -B .claude/hooks/packet_merge.py A B. The script's selftest is
the proof: python -S -B packet_merge.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "packet_merge.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.merge installed")
