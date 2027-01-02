"""deck show: one-push command strings

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["nosuch"], "nosuch")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    spec = runner.all_strings()[a[0]]
    p(json.dumps({k: v for k, v in spec.items()}, indent=1))
    return 0
