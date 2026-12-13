"""Install guide_terms.py: words the README defines in its `| Word | Means |` tables are explained when a prompt uses them.

    python <GithubMaster>/loadout/kits/guide/guide/guide.terms/install.py <repo>

Adds guide_terms.py as a UserPromptSubmit hook. Silent unless a prompt uses a defined word. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guide_terms.py", {"UserPromptSubmit": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guide.terms installed")
