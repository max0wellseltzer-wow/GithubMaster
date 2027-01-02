"""deck runs: recent runs (logs in DECK_HOME/runs), busy locks

Its EXAMPLES are its test (it runs on the test's empty home)."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "")]  # an empty home lists no runs; the example proves it runs
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    for r in core.state()["runs"][-int(a[0] if a else 10):]:
        p(f"{'ok    ' if r['ok'] else 'FAILED'} {r['string']:<16} {r['secs']:>4}s {r.get('by', '')}@{r.get('host', '')} {r['log']}")
    return 0
