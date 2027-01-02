"""deck after: ID waits for BEFORE (deck start refuses it until they are done)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_kernel.py', 'tests/test_xbreed.py')


def after(a, as_json):
    rem = _bool(a, "--remove")
    if len(a) < 2:
        print("deck after ID BEFORE... [--remove]")
        return 2
    print(core.change("task_after", tid=a[0], before=a[1:], remove=rem))
    return 0


run = after
