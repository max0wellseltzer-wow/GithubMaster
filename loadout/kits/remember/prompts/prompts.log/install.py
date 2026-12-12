"""Keeps the last 30 prompts, and after /clear or a compact reminds the session of the last three.

    python <GithubMaster>/loadout/kits/remember/prompts/prompts.log/install.py <repo>

UserPromptSubmit logs; SessionStart (clear, compact) shows three. Tool: prompts_log.py [N]. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "prompts_log.py", {"UserPromptSubmit": "", "SessionStart": "clear|compact"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("prompts.log installed")
