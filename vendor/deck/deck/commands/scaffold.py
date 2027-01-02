"""deck scaffold: a new command is one new file, deck/commands/NAME.py: help, MCP

Its EXAMPLES are its test."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "deck scaffold command")]
COVERED_BY = ()


def scaffold_(a, as_json):
    from deck.base import scaffold
    return scaffold.main(a, as_json)


run = scaffold_
