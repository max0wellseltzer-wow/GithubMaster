"""deck compost: steps written by hand in 3+ tasks: a flow waiting to be made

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


def compost(a, as_json):
    from deck.see import insight
    rows = insight.compost(core.state())
    if as_json:
        _json([{"tasks": n, "step": x, "ids": ids} for n, x, ids in rows])
        return 0
    for n, x, ids in rows:
        print(f"{n} tasks wrote: {x}  ({', '.join(ids)})")
    print("make a flow of them: a TOML file in DECK_HOME/flows/" if rows else "no step repeats in 3+ tasks yet")
    return 0


run = compost
