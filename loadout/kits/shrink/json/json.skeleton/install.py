"""A big JSON output reaches the session as its skeleton: the keys, the types, the lengths.

    python <GithubMaster>/loadout/kits/shrink/json/json.skeleton/install.py <repo>

Copies json_skeleton.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook for Bash and
PowerShell. Silent on small output and on anything that is not JSON. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "json_skeleton.py", {"PostToolUse": "Bash|PowerShell"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("json.skeleton installed")
