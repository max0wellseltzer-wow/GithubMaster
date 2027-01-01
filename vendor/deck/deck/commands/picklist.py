"""deck picklist: the task's files, one per line, most edited first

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


def picklist(a, as_json):
    from deck.remember import memory
    s = core.state()
    t = _task_or_active(s, a)
    rows = memory.task_files(s, t["id"], int(_flag(a, "--top", 12)))
    if as_json:
        _json([{"file": f, "edits": e, "reads": r} for f, e, r in rows])
        return 0
    print("\n".join(f for f, _, _ in rows) or f"{t['id']}: no files seen yet")
    return 0


run = picklist
