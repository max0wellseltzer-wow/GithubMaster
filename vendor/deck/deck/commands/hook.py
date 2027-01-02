"""deck hook: what Claude Code's hooks call, `deck hook EVENT` with the event JSON on stdin (not for typing)

No test runs it yet: tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = "EVENT"
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # none: it starts something, or needs a live link
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    return hooks.main(a[0])
