"""deck repos: every repo: branch, ahead/behind, dirty files, last commit, stale branches

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_repos_health.py',)


def run(a: list, as_json: bool) -> int:
    from deck.remember import repos
    rows = repos.health()
    _json(rows) if as_json else p(repos.health_text(rows))
    return 0
