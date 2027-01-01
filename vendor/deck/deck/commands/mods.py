"""deck mods: every plugin, marketplace entry and mod in the repos; on here?

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_reach.py',)


def run(a: list, as_json: bool) -> int:
    from deck.commands.graph import shared
    return shared("mods", a, as_json)
