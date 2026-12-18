"""packet.stale: a SessionStart hook that prints the lines of the state packet whose files have changed.

    python -B <GithubMaster>/loadout/kits/remember/packet/packet.stale/install.py <repo>

Copies packet_stale.py and hookkit.py to .claude/hooks/ and wires SessionStart to run packet_stale.py --hook. Its selftest is the
proof: python -S -B packet_stale.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "packet_stale.py", {"SessionStart": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.stale installed")
