"""deck q: ask Deck's records (tasks, runs, sessions, journal, fired...)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_cmd_cascade.py', 'tests/test_query.py')


def q_(a, as_json):
    from deck.see import query
    return query.main(a, as_json)


run = q_
