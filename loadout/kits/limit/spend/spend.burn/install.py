"""spend.burn: Prints turns left at the pace of the last five turns.

    python <GithubMaster>/loadout/kits/limit/spend/spend.burn/install.py <repo>

Adds a UserPromptSubmit hook; copies spend_burn.py and kits/hookkit.py to .claude/hooks/. It reads the csv that
spend.perturn writes (install that piece beside it, or it says nothing). Why: card 128 (budget.forecast x
budget.meter). Cost every session: about 20 bytes a prompt; one hook run a prompt. Measured: not measured.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_burn.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.burn installed")
