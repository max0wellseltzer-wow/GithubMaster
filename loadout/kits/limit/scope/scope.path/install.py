"""Install the path scope (scope_path.py): a prompt `scope: <path>` limits the session's edits to that path.

    python <GithubMaster>/loadout/kits/limit/scope/scope.path/install.py <repo>

Copies scope_path.py and kits/hookkit.py to .claude/hooks/ and adds it as a UserPromptSubmit hook (reads the
prompt) and a PreToolUse hook on Write, Edit and MultiEdit (refuses outside the scope). Silent while no scope is
set. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "scope_path.py", {"UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("scope.path installed")
