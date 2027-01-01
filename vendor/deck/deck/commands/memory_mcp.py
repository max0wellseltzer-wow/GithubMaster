"""deck memory-mcp: Deck memory alone as an MCP server (remember, recall, get, forget, files, lessons, questions, ask, answer, memory_report)

No test runs it yet: tests/test_plugins.py UNTESTED names it."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []  # none: it starts something, or needs a live link
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.interfaces import memmcp
    return memmcp.serve()
