"""deck claim: see `deck help claim`

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py', 'tests/test_panel.py')


def run(a: list, as_json: bool) -> int:
    sid = _sid() or _flag(a, "--session")
    p(c("session_join", sid=sid, kind=runner.here(), cwd=os.getcwd(), link=hooks.link(), task=a[0]))
    return 0
