"""packet.expiry: moves state-packet lines older than N days under `expired:`, so a session does not load them.

    python -B <GithubMaster>/loadout/kits/remember/packet/packet.expiry/install.py <repo>

Copies expiry.py to .claude/hooks/. Run it by hand: python -S -B .claude/hooks/expiry.py PACKET --days N. The script's
selftest is the proof: python -S -B expiry.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "expiry.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.expiry installed")
