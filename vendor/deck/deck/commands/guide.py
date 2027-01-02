"""deck guide: how a Claude session works with Deck (also the MCP server's instructions)

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "DECK GUIDE")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    from deck.base.cli import GUIDE
    p(GUIDE)
    return 0
