"""deck discharge: a drafted handoff (Done / Left / Watch) from what Deck saw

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
COVERED_BY = ('tests/test_xbreed3.py',)


def discharge(a, as_json):
    from deck.see import insight
    s = core.state()
    t = _task_or_active(s, a)
    text = insight.discharge(s, t)
    if as_json:
        _json({"task": t["id"], "handoff": text})
    else:
        print(text)
        print(f'  save it: deck handoff --task {t["id"]} "{text}"')
    return 0


run = discharge
