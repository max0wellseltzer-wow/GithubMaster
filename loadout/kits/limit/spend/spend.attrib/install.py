"""spend.attrib: Bytes of tool calls by top directory, top three at turn end.

    python <GithubMaster>/loadout/kits/limit/spend/spend.attrib/install.py <repo>

Adds a Stop hook; copies spend_attrib.py and kits/hookkit.py to .claude/hooks/. It shows the owner the top 3 top
directories by tool-call bytes. Why: card 130 (budget.bill x an Alchemy compute-governor skill). Cost every
session: 0 at start; one hook run a turn. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_attrib.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.attrib installed")
