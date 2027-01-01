"""deck mcp: MCP server on stdin/stdout: Deck as tools for any LLM client; lists 13 everyday tools + deck_tool (the rest); --full lists all

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py',)


def run(a: list, as_json: bool) -> int:
    from deck.interfaces import mcp
    return mcp.serve(full=True if "--full" in a else None)
