"""deck board: the control panel: projects, tasks, sessions, queue, recent log (one page)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py', 'tests/test_deck.py', 'tests/test_live.py')


def run(a: list, as_json: bool) -> int:
    b = core.board(core.state(max_age=60))
    _json(b) if as_json else p(core.board_text(b))
    return 0
