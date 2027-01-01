"""deck vault: Obsidian vaults: notes and links; Deck's state as a vault

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_reach.py',)


def run(a: list, as_json: bool) -> int:
    from deck.commands.graph import shared
    return shared("vault", a, as_json)
