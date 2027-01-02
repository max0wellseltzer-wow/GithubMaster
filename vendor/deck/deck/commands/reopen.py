"""deck reopen: a done task back to todo; its episode says it was reopened

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_kernel.py', 'tests/test_xbreed2.py')


def reopen(a, as_json):
    if len(a) < 2:
        print("deck reopen ID WHY")
        return 2
    print(core.change("task_reopen", tid=a[0], why=" ".join(a[1:]), who=_who()))
    return 0


run = reopen
