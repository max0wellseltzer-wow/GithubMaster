"""deck verify: triangulate: each fact Deck keeps vs an independent source (deck/fix/verify.py)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_verify.py',)


def run(a: list, as_json: bool) -> int:
    from deck.fix import verify
    rows = verify.run()
    _json(rows) if as_json else p(verify.text(rows))
    return 1 if any(r["agree"] is False for r in rows) else 0
