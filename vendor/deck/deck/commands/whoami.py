"""deck whoami: more than one person: roles (deck/base/people.py)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_people.py',)


def run(a: list, as_json: bool) -> int:
    from deck.commands.people import shared
    return shared("whoami", a, as_json)
