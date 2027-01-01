"""deck name: see `deck help name`

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_panel.py', 'tests/test_recall_layer.py')


def run(a: list, as_json: bool) -> int:
    p(c("session_name", sid=a[0], label=" ".join(a[1:])))
    return 0
