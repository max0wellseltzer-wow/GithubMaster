"""deck standup: what happened, what is now, what blocks (agile standup, by code)

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def standup(a, as_json):
    from deck.see import insight
    r = insight.standup(core.state(max_age=60), float(_flag(a, "--hours", 24)))
    _json(r) if as_json else print(insight.standup_text(r))
    return 0


run = standup
