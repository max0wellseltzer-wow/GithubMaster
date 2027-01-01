"""deck queue: strings waiting for Max / the desktop

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed5.py',)


def run(a: list, as_json: bool) -> int:
    if as_json:
        _json(core.state()["queue"])
        return 0
    for q in sorted(core.state()["queue"], key=lambda q: (q["status"] != "waiting", q.get("sev", 2))):
        p(f"{q['id']} {q['status']:<8} {q['string']} (by {q['by']}, {q['where']})" + (f" sev {q['sev']}" if q.get("sev") else ""))
    return 0
