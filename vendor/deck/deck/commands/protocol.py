"""deck protocol: standing orders given whole at every start; numbers in answers checked at each stop when the protocol asks

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py',)


def run(a: list, as_json: bool) -> int:
    from deck.commands.bank import shared
    return shared("protocol", a, as_json)
