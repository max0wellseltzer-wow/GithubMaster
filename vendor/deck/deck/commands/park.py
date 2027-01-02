"""deck park: one active task per project; starting one parks that project's other

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py', 'tests/test_round13.py')


def run(a: list, as_json: bool) -> int:
    if _bool(a, "--freeze"):  # hibernation: the uncommitted diff is kept under the task's id first
        from deck.work import crossbred
        crossbred.stash([a[0]], False)
    p(c("task_park", tid=a[0]))
    return 0
