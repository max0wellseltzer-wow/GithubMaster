"""Install guide_steps.py: a prompt that asks how to do something gets told to answer in exact numbered steps.

    python <GithubMaster>/loadout/kits/guide/guide/guide.steps/install.py <repo>

Adds guide_steps.py as a UserPromptSubmit hook. A few words of context only on a how-to prompt. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guide_steps.py", {"UserPromptSubmit": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guide.steps installed")
