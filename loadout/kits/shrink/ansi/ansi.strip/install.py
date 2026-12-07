"""Shell output full of color codes and progress-bar rewrites reaches the session without them.

    python <GithubMaster>/loadout/kits/shrink/ansi/ansi.strip/install.py <repo>

Copies ansi_strip.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook for Bash and
PowerShell. Silent on small or clean output. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "ansi_strip.py", {"PostToolUse": "Bash|PowerShell"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ansi.strip installed")
