"""deck eta: dead reckoning: open steps x pace = minutes left and a finish time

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
COVERED_BY = ('tests/test_xbreed6.py',)


def eta(a, as_json):
    from deck.see import insight
    s = core.state()
    r = insight.eta(s, _task_or_active(s, a))
    if as_json:
        _json(r)
    elif r["minutes"] is None:
        print(f"{r['task']}: {r['left']} step(s) left; no pace yet (ticked steps carry their time from now on)")
    else:
        print(f"{r['task']}: {r['left']} step(s) left x {r['pace_min']} min ({r['from']}) = ~{r['minutes']} min, "
              f"done about {r['finish_utc']} UTC")
    return 0


run = eta
