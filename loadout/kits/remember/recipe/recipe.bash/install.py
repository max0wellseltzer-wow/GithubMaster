"""Records each shell command that succeeded, per session, so the owner can replay what a session did as a script.

    python <GithubMaster>/loadout/kits/remember/recipe/recipe.bash/install.py <repo>

PostToolUse Bash records. Tool: recipe_bash.py [session_id|last] prints the script. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "recipe_bash.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recipe.bash installed")
