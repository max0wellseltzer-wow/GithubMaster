"""deck install-memory: Deck memory alone as an MCP server (remember, recall, get, forget, files, lessons, questions, ask, answer, memory_report)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_roadmap.py',)


def run(a: list, as_json: bool) -> int:
    from deck.interfaces import memmcp
    p(memmcp.install(a[0] if a else "."))
    return 0
