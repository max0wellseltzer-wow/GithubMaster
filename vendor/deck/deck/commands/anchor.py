"""deck anchor: file:line and commit pointers in a note, followed across edits

Its EXAMPLES are its test."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "pointer")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    """Its whole body is deck/remember/anchors.py's main(argv)."""
    import importlib
    return importlib.import_module("deck.remember.anchors").main(list(a))
