"""deck oblique: the note shown least (break the ranking); a lateral prompt when stuck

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


def oblique(a, as_json):
    from deck.see import insight
    card = insight.oblique(" ".join(a))
    core.change("log_add", who=_who(), text=f"oblique: {card}")
    print(card)
    return 0


run = oblique
