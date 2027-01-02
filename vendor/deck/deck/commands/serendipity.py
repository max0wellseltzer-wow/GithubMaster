"""deck serendipity: the note shown least (break the ranking); a lateral prompt when stuck

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def serendipity(a, as_json):
    from deck.see import insight
    from deck.remember import memory
    s = core.state()
    k = insight.serendipity(s)
    if not k:
        print("no notes yet")
        return 0
    memory.mark([k], "shown")
    print(f"from the back of the shelf: {memory.line(s, k)}")
    return 0


run = serendipity
