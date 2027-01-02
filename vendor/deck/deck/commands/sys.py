"""deck sys: operate brain, autotrade.2, GithubMaster, assay, Forge, Ember (deck sys help)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_operate.py',)


def run(a: list, as_json: bool) -> int:
    from deck.run import operate
    return operate.cli(a + ["--json"] * as_json, by=("claude " + _sid()[:8]) if runner.is_agent() else people.me())
