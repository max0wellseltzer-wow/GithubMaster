"""deck project: (the ONE main project)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py', 'tests/test_bank.py', 'tests/test_best4.py')


def run(a: list, as_json: bool) -> int:
    if a[0] == "add":
        goal, dw = _flag(a, "--goal", ""), _flag(a, "--done-when", "")
        p(c("project_add", name=a[1], goal=goal, done_when=dw))
    elif a[0] == "list":
        s = core.state()
        for k, v in s["projects"].items():
            p(f"{'*' if k == s['focus'] else ' '} {k}: {v.get('goal', '')}")
    return 0
