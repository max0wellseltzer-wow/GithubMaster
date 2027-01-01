"""deck step: progress inside a task (ID defaults to the active task)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "step"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py', 'tests/test_deck.py', 'tests/test_operate.py')


def run(a: list, as_json: bool) -> int:
    run, expect, verify = _flag(a, "--run", ""), _flag(a, "--expect", ""), _bool(a, "--verify")
    extra = {k: v for k, v in (("expect", expect), ("verify", verify)) if v}
    p(c("step_add", tid=a[0], text=" ".join(a[1:]), run=run, **extra))
    return 0
