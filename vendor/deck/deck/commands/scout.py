"""deck scout: scouting report: shaky strings, hot files, where sessions drift, what fails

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
COVERED_BY = ('tests/test_xbreed4.py',)


def scout(a, as_json):
    from deck.see import insight
    r = insight.scout(core.state())
    if as_json:
        _json(r)
        return 0
    for k, label in (("strings", "SHAKY STRINGS"), ("hot_files", "HOT FILES"), ("drift", "DRIFT"), ("trouble", "TROUBLE")):
        print(f"{label}: " + ("; ".join(r[k]) if r[k] else "-"))
    return 0


run = scout
