"""handoff.census: counts the paths and sha tokens a handoff names, and says which are missing on disk (card 241).

    python -B <GithubMaster>/loadout/kits/remember/handoff/handoff.census/install.py <repo>

Copies handoff_census.py and hookkit.py to .claude/hooks/ and adds one Stop hook. The script's own --selftest is the
proof. Silent unless a HANDOFF.md written in the last 15 minutes names something that is no longer there.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "handoff_census.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.census installed")
