"""deck blindspots: files in the task's paths no session ever opened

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
COVERED_BY = ('tests/test_xbreed2.py',)


def blindspots(a, as_json):
    from deck.see import insight
    root = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    s = core.state()
    t = _task_or_active(s, a)
    rows = insight.blindspots(s, t, root)
    if as_json:
        _json(rows)
    else:
        print(f"{t['id']}: in its paths, never opened by its sessions (largest first):" if rows else
              f"{t['id']}: every file in its paths was opened")
        print("\n".join("  " + r for r in rows)) if rows else None
    return 0


run = blindspots
