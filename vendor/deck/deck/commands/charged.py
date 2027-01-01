"""deck charged: tasks ready to go with steps written and none done: cheapest starts

Moved unchanged from deck/base/extras.py. Its EXAMPLES are its test."""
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
EXAMPLES = [([], "charged")]
COVERED_BY = ()


def charged(a, as_json):
    from deck.see import insight
    rows = insight.charged(core.state())
    if as_json:
        _json([{"id": t["id"], "title": t["title"], "steps": len(t["steps"])} for t in rows])
        return 0
    print("\n".join(f"{t['id']:>4} {len(t['steps']):>2} steps  {t['title']}" for t in rows) or "no charged tasks")
    return 0


run = charged
