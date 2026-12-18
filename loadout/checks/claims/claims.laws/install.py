"""claims.laws: the finish rule a repo writes in its CLAUDE.md is held by code, not only told.

    python <GithubMaster>/loadout/checks/claims/claims.laws/install.py <repo>

Stop hook. Reads the finish rules in CLAUDE.md ("Done when `CMD` prints `X`", or Deck's "before finishing ... `CMD`
must print `X`"). When the session edited files since the person last spoke and no run of CMD after the last edit
printed X, it sends the session back once, naming the rule. Never runs the command itself; silent when nothing was
edited or no rule is written. Copies claims_laws.py and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe
to run again.
Why: ported from Deck (deck/lace/laws.py) in the 2026-12-18 Deck x GHM cross-pollination
(workshop/research/2026-12-18_deck-graft/): the top unbuilt hub of its map. GithubMaster's own "Done when
verifyGHM prints VERIFY OK" was held by nothing: Deck's reader does not know that phrasing and checks.txt lacks it.
Cost every session: 0 bytes at start; one python -S run per Stop (reads CLAUDE.md and, when a rule exists, the
transcript); 0 tokens when silent, one reason when it sends back. Measured: selftest only (no bench row).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_laws.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.laws installed")
