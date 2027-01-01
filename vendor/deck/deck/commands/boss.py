"""deck boss: the hardest step gets the strongest model | park with the diff stashed

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_round13.py',)


def run(a: list, as_json: bool) -> int:
    tid, n = (a[0], a[1]) if len(a) > 1 and not a[1].startswith("--") else (_active_id(core.state()), a[0])
    p(c("step_boss", tid=tid, n=n, on=not _bool(a, "--off")))
    return 0
