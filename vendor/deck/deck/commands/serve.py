"""deck serve: Max's dashboard: a button per string

No test runs it yet: tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # none: it starts something, or needs a live link
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.interfaces import web
    web.serve(int(_flag(a, "--port", 8765)), float(_flag(a, "--worker", 0)))
    return 0
