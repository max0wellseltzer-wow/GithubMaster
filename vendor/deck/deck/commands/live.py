"""deck live: the live link alone (the window and serve start it): the slot, mid-response instructions, context sizes; milliseconds a hook

No test runs it yet: tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # none: it starts something, or needs a live link
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    return live.serve_forever(int(_flag(a, "--port", live.PORT)), _bool(a, "--public"))
