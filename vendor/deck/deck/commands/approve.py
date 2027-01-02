"""deck approve: strings waiting for Max / the desktop

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py',)


def run(a: list, as_json: bool) -> int:
    q = next((q for q in core.state()["queue"] if q["id"] == a[0]), None)
    if runner.is_agent() and q and runner.users_own(core.queued(q)[0]):
        p(f"deck approve: {q['string']} needs the user's own yes (deck inbox, or the queue in the Deck window). "
          "A session asks: deck ask-max QUESTION")
        return 2
    p(c("queue_set", qid=a[0], status="approved"))
    return 0
