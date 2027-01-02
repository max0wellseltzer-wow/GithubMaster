"""deck timebox: a budget in minutes from now; the brief shows used/budget (0 removes)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py', 'tests/test_xbreed2.py', 'tests/test_xbreed3.py')


def timebox(a, as_json):
    if len(a) < 2:
        print("deck timebox ID MINUTES (0 removes it)")
        return 2
    print(core.change("task_timebox", tid=a[0], minutes=float(a[1])))
    return 0


run = timebox
