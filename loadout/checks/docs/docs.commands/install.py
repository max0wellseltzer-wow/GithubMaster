"""Install the docs command check (docs_commands.py): a command written in a .md file is checked when the file is written.

    python <GithubMaster>/loadout/checks/docs/docs.commands/install.py <repo>

Copies docs_commands.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Edit, Write and
MultiEdit. `/plugin` lines must be a form Claude Code takes; `python x/y.py` and `sh x/y.sh` paths must exist. At
most 5 findings per edit, each once per session. Never blocks. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "docs_commands.py", {"PostToolUse": "Edit|Write|MultiEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("docs.commands installed")
