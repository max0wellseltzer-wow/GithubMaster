"""deck intent: why the task exists: the brief shows it so a session can adapt

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def intent(a, as_json):
    if not a:
        print("deck intent ID TEXT (empty TEXT removes it)")
        return 2
    print(core.change("task_intent", tid=a[0], text=" ".join(a[1:])))
    return 0


run = intent
