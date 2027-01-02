"""deck cascade: cheap model first, a check in code decides, bigger only on failure

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "brace"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_cmd_cascade.py',)


def cascade_(a, as_json):
    from deck.brace import cascade
    return cascade.main(a, as_json)


run = cascade_
