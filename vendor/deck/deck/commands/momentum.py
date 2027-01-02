"""deck momentum: done today and this week, the streak, progress bars, the nearest win, recent wins."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "[--json]"
JOB = "see"
TOOL = None  # deck_momentum is written by hand in deck/interfaces/mcp.py
EXAMPLES = [([], "DECK PULSE")]


def run(a: list, as_json: bool) -> int:
    from deck.work import momentum
    pl = momentum.pulse(core.state(max_age=60))
    _json(pl) if as_json else p(momentum.text(pl))
    return 0
