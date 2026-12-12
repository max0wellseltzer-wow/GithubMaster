"""Install the file-claim check (claims_files.py): "I created `x`" is not said about a file that does not exist.

    python <GithubMaster>/loadout/checks/claims/claims.files/install.py <repo>

Copies claims_files.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. claims.tests' twin. One
process per stop; no tokens unless it blocks, and then once. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_files.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.files installed")
