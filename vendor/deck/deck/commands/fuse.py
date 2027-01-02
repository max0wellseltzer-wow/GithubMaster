"""deck fuse: one breaker for every paid launch: blows on a steady beat or a burst

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import store

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_fuse.py',)


def run(a: list, as_json: bool) -> int:
    """Its whole body is deck/brace/fuse.py's main(argv)."""
    import importlib
    return importlib.import_module("deck.brace.fuse").main(list(a))
