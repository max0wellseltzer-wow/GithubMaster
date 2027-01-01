"""deck premortem: imagine the task failed: the likely whys Deck already knows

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
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def premortem(a, as_json):
    from deck.see import insight
    s = core.state(max_age=60)
    t = _task_or_active(s, a)
    risks = insight.premortem(s, t)
    _json([{"weight": w, "why": y} for w, y in risks]) if as_json else print(insight.premortem_text(t, risks))
    return 0


run = premortem
