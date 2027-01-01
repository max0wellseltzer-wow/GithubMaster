"""deck promise: commitments; the brief shows them when due or late

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core
from deck.commands.promises import promises  # one copy: the list lives in promises.py

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def promise(a, as_json):
    if a[:1] == ["keep"] and len(a) > 1:
        print(core.change("promise_keep", pid=a[1], who=_who()))
        return 0
    by = _flag(a, "--by", "")
    if not a:
        return promises(a, as_json)
    if not by:
        print("deck promise TEXT --by YYYY-MM-DD")
        return 2
    print(core.change("promise_add", text=" ".join(a), by=by, who=_who()))
    return 0


run = promise
