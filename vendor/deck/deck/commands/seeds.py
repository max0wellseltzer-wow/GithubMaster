"""deck seeds: the seed bank: ideas kept dormant, grown into tasks

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def seeds(a, as_json):
    rows = core.state().get("seeds") or []
    if as_json:
        _json(rows)
        return 0
    print("\n".join(f"{x['id']:>5} {x['t'][:10]} {x['text']}" for x in rows) or "the seed bank is empty (deck seed TEXT)")
    return 0


run = seeds
