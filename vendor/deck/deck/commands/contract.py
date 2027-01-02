"""deck contract: prove the commands every repo's CLAUDE.md tells sessions to type still work here (docs/CONTRACT.md)

Runs each pinned command in a throwaway DECK_HOME (nothing here changes), checks each holder in the code, and says
whether the repos next to Deck carry one version of the Deck block. Exit 1 when the contract is broken."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "[--json]"
JOB = "fix"
TOOL = None
EXAMPLES: list = [([], "CONTRACT HOLDS")]


def run(a: list, as_json: bool) -> int:
    from deck.fix import contract
    r = contract.check()
    _json(r) if as_json else p(contract.text(r))
    return 0 if contract.ok(r) else 1
