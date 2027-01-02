"""deck answer: open questions: a handoff's Watch: becomes one too; they ride on the card of matching work until answered

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_roadmap.py',)


def run(a: list, as_json: bool) -> int:
    p(c("question_answer", key=a[0], text=" ".join(a[1:]), who=_who()))
    return 0
