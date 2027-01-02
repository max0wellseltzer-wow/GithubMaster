"""guard.signet: a transcript row in the owner's name that never arrived as a prompt is named (guard_signet.py).

    python <GithubMaster>/loadout/guards/guard/guard.signet/install.py <repo>

UserPromptSubmit stamps the prompt; PreToolUse checks the new transcript rows and refuses a call that names the key's
folder (~/.claude/ghm-seal). Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_signet.py",
                       {"UserPromptSubmit": "", "PreToolUse": "Bash|PowerShell|Read|Edit|Write|MultiEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.signet installed")
