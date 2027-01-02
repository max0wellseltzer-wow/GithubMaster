"""deck swap: move a task to another model/effort: a fresh session from Deck's card

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def run(a: list, as_json: bool) -> int:
    from deck.commands.retire import shared
    return shared("swap", a, as_json)
