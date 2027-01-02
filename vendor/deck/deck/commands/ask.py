"""deck ask: open questions: a handoff's Watch: becomes one too; they ride on the card of matching work until answered

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_roadmap.py',)


def run(a: list, as_json: bool) -> int:
    tid = _flag(a, "--task", "")
    if not tid:
        t = core.session_task(core.state(), _sid())
        tid = t["id"] if t else ""
    p(c("question_ask", text=" ".join(a), tid=tid, who=_who()))
    return 0
