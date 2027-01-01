"""deck hold: see `deck help hold`

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_lace_core.py', 'tests/test_live.py')


def run(a: list, as_json: bool) -> int:
    p(c("session_hold", sid=a[0], reason=" ".join(a[1:]) or "held by the user"))
    return 0
