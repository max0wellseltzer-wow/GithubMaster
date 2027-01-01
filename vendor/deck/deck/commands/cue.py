"""deck cue: a cue the brief shows when the task reaches step N

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed4.py',)


def cue(a, as_json):
    if len(a) < 2:
        print("deck cue ID N TEXT (no TEXT removes it)")
        return 2
    print(core.change("task_cue", tid=a[0], n=int(a[1]), text=" ".join(a[2:])))
    return 0


run = cue
