"""deck unnote: memory base; a revision keeps "was X because WHY"

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def run(a: list, as_json: bool) -> int:
    if a and a[0].startswith("decision-") and runner.is_agent():
        p("deck: a decision is not reopened by a session; only the user changes one")
        return 3
    p(c("note_del", key=a[0]))
    return 0
