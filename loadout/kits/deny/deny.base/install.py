"""Deny rules for what cannot be taken back: secrets read into the transcript, rewritten or deleted
GitHub history, thrown-away uncommitted work. Deny rules run before auto mode and cannot be
overridden by it.

    python C:/GithubMaster/loadout/kits/deny/deny.base/install.py <repo>

Stacks on anything; merged with any deny rules already there.
"""

import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

DENY = [
    "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(~/.ssh/**)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)",
    "Bash(git push --delete*)", "Bash(git push * --delete*)", "Bash(git push --mirror*)",
    "Bash(git reset --hard*)", "Bash(git clean -f*)", "Bash(git checkout -- .*)", "Bash(git restore .*)",
    "Bash(git stash drop*)", "Bash(git stash clear*)", "Bash(git filter-branch*)", "Bash(git filter-repo*)",
    "Bash(gh repo delete*)",
    "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)",
    "Bash(git add -A*)", "Bash(git add --all*)",
    "Edit(data/records/**)", "Write(data/records/**)",
]


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=DENY)


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("deny.base installed")
