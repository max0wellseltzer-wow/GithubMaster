"""deck cost: the tasks waiting on this one, all the way down the chain

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401
from deck.base.extras import _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed7.py',)


def cost(a, as_json):
    from deck.see import insight
    s = core.state()
    t = _task_or_active(s, a)
    rows = insight.cost(s, t["id"])
    if as_json:
        _json([x["id"] for x in rows])
        return 0
    print(f"{t['id']} holds up {len(rows)} task(s)" + (": " + ", ".join(f"{x['id']} {x['title'][:30]}" for x in rows)
                                                       if rows else ""))
    return 0


run = cost
