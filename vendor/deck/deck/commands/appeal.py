"""deck appeal: a held session's one line to Max (shown on the board; wake clears it)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed3.py',)


def appeal(a, as_json):
    sid = _flag(a, "--session") or _sid()
    if not sid or not a:
        print("deck appeal TEXT (from a held session)")
        return 2
    print(core.change("session_appeal", sid=sid, text=" ".join(a)))
    return 0


run = appeal
