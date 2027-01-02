"""deck expire: Max: drop queued strings waiting longer than N days (7)

Tests that run it: COVERED_BY."""
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, people
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def expire(a, as_json):
    if _max_only("expire"):
        return 2
    days = float(_flag(a, "--days", 7))
    before = _t.strftime("%Y-%m-%d %H:%M:%S", _t.gmtime(max(0.0, _t.time() - days * 86400)))
    print(core.change("queue_expire", before=before, who=people.me()))
    return 0


run = expire
