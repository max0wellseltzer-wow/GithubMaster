"""deck scale: how near each limit this Deck is (write, recall, sizes), measured now

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_scale.py',)


def run(a: list, as_json: bool) -> int:
    from deck.fix import scale
    m = scale.measure()
    _json(dict(m, warnings=scale.warnings(m))) if as_json else p(scale.text(m))
    return 1 if scale.warnings(m) else 0
