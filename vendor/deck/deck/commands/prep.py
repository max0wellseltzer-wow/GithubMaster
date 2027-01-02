"""deck prep: open tasks and what they lack before they start (steps, paths, gate, intent, timebox)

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
COVERED_BY = ('tests/test_xbreed5.py',)


def prep(a, as_json):
    from deck.see import insight
    rows = insight.prep(core.state())
    if as_json:
        _json([{"id": t["id"], "title": t["title"], "missing": m} for t, m in rows])
        return 0
    print("\n".join(f"{t['id']:>4} {t['title'][:50]:<50} needs: {', '.join(m)}" for t, m in rows) or "every open task is prepared")
    return 0


run = prep
