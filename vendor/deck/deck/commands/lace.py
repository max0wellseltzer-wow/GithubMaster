"""deck lace: braces that take work off the model (deck/lace/): on/off, what each did

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "brace"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_lace_core.py',)


def lace_(a, as_json):
    from deck.brace import lacecli
    return lacecli.main(a, as_json)


run = lace_
