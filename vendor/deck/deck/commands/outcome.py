"""deck outcome: forecasts with a probability, judged, scored (Brier)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py',)


def outcome(a, as_json):
    if len(a) < 2 or a[1] not in ("yes", "no"):
        print("deck outcome ID yes|no")
        return 2
    print(core.change("task_outcome", tid=a[0], hit=a[1] == "yes"))
    return 0


run = outcome
