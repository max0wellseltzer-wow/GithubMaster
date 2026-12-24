"""spend.perturn: Per-turn token estimate from the transcript, appended to a csv.

    python <GithubMaster>/loadout/kits/limit/spend/spend.perturn/install.py <repo>

Adds one Stop hook; copies spend_perturn.py and kits/hookkit.py to .claude/hooks/. Each turn's bytes/4 go to
scratch/spend/turns.csv. Why: card 121 (budget.meter x turn-cost-by-tag): the meter gives a session total only.
Cost every session: 0 at start; one hook run a turn. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_perturn.py", {"Stop": ""}, "--hook")
    settings_merge.ignore(repo, ["scratch/spend/"], "spend.perturn: what each turn cost, this machine's only")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.perturn installed")
