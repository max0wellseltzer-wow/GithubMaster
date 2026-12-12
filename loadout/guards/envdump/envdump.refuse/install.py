"""Install the env-dump guard (envdump_refuse.py): a shell command that would print secrets is refused.

    python <GithubMaster>/loadout/guards/envdump/envdump.refuse/install.py <repo>

Copies envdump_refuse.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Bash. One
process per shell command; no tokens unless it refuses. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "envdump_refuse.py", {"PreToolUse": "Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("envdump.refuse installed")
