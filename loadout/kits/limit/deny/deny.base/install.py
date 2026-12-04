"""Deny rules for what cannot be taken back: secrets read into the transcript, rewritten or deleted
GitHub history, thrown-away uncommitted work. Deny rules run before auto mode and cannot be
overridden by it. Three ask rules: every `git commit`, `git push` and `claude plugin ...` waits for
Max's yes, in every permission mode.

    python <GithubMaster>/loadout/kits/limit/deny/deny.base/install.py <repo>

Stacks on anything; merged with any deny and ask rules already there.
"""

import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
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
# settings_merge writes every rule here in every form. `claude plugin` installs, removes and switches plugins
# for the whole PC. Max, 2026-11-17, asked whether a session can do that without him. It could. Now it asks.
ASK = ["Bash(git commit*)", "Bash(git push*)", "Bash(claude plugin*)"]


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=DENY, ask=ASK)


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.base installed")
