"""deck history: progress log shared by every session

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_panel.py', 'tests/test_xbreed.py')


def run(a: list, as_json: bool) -> int:
    for x in core.state()["log"][-int(a[0] if a else 15):]:
        p(f"{x['t']} {x['who']}: {x['text']}")
    return 0
