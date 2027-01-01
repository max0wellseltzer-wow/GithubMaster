"""deck seed: the seed bank: ideas kept dormant, grown into tasks

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core
from deck.commands.seeds import seeds  # one copy: the list lives in seeds.py

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def seed(a, as_json):
    drop = _flag(a, "--drop")
    if drop:
        print(core.change("seed_drop", sid=drop))
        return 0
    if not a:
        return seeds(a, as_json)
    print(core.change("seed_add", text=" ".join(a), who=_who()))
    return 0


run = seed
