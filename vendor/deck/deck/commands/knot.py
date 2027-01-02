"""deck knot: chain the look blocks in one call (deck knot words: the vocabulary)

Its EXAMPLES are its test."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "find WORDS")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    """Its whole body is deck/remember/knot.py's main(argv)."""
    import importlib
    return importlib.import_module("deck.remember.knot").main(list(a))
