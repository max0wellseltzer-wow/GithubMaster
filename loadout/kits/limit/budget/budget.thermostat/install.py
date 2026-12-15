"""What should happen as the next turn's price rises: nothing under a band, a hint inside it, seal-and-/clear above it.

    python <GithubMaster>/loadout/kits/limit/budget/budget.thermostat/install.py <repo>

Card 050. Rests on system 3 and round 1's lead about the compaction window. Why: the price of a turn climbs with the
context; a session told at the right level can hand wide reading to a helper, then seal a handbrief and start clean.
UserPromptSubmit reads .claude/state/price.json (budget.meter writes it) and speaks only when the band changes. Needs
budget.meter beside it to have a price to read; silent without. Cost every session: one file read a turn, a line when the
band changes. Floor: the grade on the long task no worse than with the bands off. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "budget_thermostat.py", {'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.thermostat installed")
