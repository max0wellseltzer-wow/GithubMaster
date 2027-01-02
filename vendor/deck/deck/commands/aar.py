"""deck aar: after-action review: planned vs happened, the gap, what to keep

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core
from deck.base.extras import _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "pass"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py', 'tests/test_xbreed2.py')


def aar(a, as_json):
    from deck.see import insight
    s = core.state()
    t = _task_or_active(s, a)
    rows = insight.aar(s, t)
    _json(rows) if as_json else print("\n".join(rows))
    return 0


run = aar
