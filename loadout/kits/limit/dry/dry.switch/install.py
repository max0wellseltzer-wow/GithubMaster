"""Install dry mode (dry_switch.py): a read-only switch for the checkout, flipped by a file, ended by the owner.

    python <GithubMaster>/loadout/kits/limit/dry/dry.switch/install.py <repo>

Copies dry_switch.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on the editing tools
and Bash. While `.claude/dry` exists nothing is written; without it the hook says nothing. The same script
turns it on and off: `python .claude/hooks/dry_switch.py on|off|status [repo]`. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dry_switch.py", {"PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dry.switch installed")
