"""deck log: progress log shared by every session

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "pass"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py', 'tests/test_deck.py', 'tests/test_memory.py')


def run(a: list, as_json: bool) -> int:
    p(c("log_add", who=_who(), text=" ".join(a)))
    return 0
