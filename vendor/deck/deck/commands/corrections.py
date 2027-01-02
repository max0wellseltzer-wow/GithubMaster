"""deck corrections: notes revised lately: old text and new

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
COVERED_BY = ('tests/test_xbreed3.py',)


def corrections(a, as_json):
    from deck.see import insight
    rows = insight.corrections(core.state(), float(_flag(a, "--days", 7)))
    if as_json:
        _json([dict(zip(("key", "t", "old", "new"), r)) for r in rows])
        return 0
    for k, t, o, n in rows:
        print(f"{t[:10]} {k}: {' '.join(o.split())[:70]}  ->  {' '.join(n.split())[:70]}")
    print("" if rows else "no note revised lately", end="\n" if not rows else "")
    return 0


run = corrections
