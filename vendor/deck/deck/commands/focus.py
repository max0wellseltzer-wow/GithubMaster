"""deck focus: (the ONE main project)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_paid.py', 'tests/test_recall_layer.py')


def run(a: list, as_json: bool) -> int:
    p(c("focus_set", project=a[0]))
    return 0
