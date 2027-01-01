"""deck tidy: see `deck help tidy`

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_panel.py')


def run(a: list, as_json: bool) -> int:
    import time as _t
    hours = float(_flag(a, "--hours", 24))
    p(c("sessions_tidy", before=_t.strftime("%Y-%m-%d %H:%M", _t.gmtime(max(0.0, _t.time() - hours * 3600)))))
    return 0
