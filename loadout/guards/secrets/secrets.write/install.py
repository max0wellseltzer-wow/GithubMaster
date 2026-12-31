"""Install the secret-write guard (secrets_write.py): a file edit that would put a secret in the repo is refused.

    python <GithubMaster>/loadout/guards/secrets/secrets.write/install.py <repo>

Copies secrets_write.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Write, Edit,
MultiEdit, NotebookEdit and the shell tools (a key typed into a command lands in the transcript and shell history). One process per edit; no tokens unless it refuses. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "secrets_write.py", {"PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash|PowerShell|Monitor"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("secrets.write installed")
