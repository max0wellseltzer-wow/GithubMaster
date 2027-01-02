"""deck spike: a fixed budget, never extended: past it the brief says report and drop

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed5.py',)


def spike(a, as_json):
    if len(a) < 2:
        print("deck spike ID MINUTES")
        return 2
    print(core.change("task_spike", tid=a[0], minutes=float(a[1])))
    return 0


run = spike
