"""deck diff: snapshot the state; what moved since a snapshot

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401
from deck.base.extras import _tagdir

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def diff(a, as_json):
    from deck.see import insight
    p = os.path.join(_tagdir(), (a[0] if a else "") + ".json")
    if not a or not os.path.isfile(p):
        print("deck diff NAME (deck tags lists them)")
        return 2
    rows = insight.state_diff(store._read_json(p, {}), core.state())
    _json(rows) if as_json else print("\n".join(rows))
    return 0


run = diff
