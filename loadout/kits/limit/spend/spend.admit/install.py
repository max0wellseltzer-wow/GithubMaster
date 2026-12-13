"""spend.admit: flags a prompt over N bytes and asks Max to confirm; never blocks (card 131).

    python <GithubMaster>/loadout/kits/limit/spend/spend.admit/install.py <repo>

Copies spend_admit.py and hookkit.py to .claude/hooks/ and adds one UserPromptSubmit hook. Limit: GHM_ADMIT_BYTES
(default 20000). Cost every session: 0 at start, one hook run a prompt. Measured: not measured. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_admit.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.admit installed")
