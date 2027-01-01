"""deck yield: who holds each repo's slot (deep work: edits, shell writes, git moves); an instruction given mid-response once SID holds it; pass it on

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "live link")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    p(live.call("yield", to=a[0] if a else "", wait_ms=3000).get("text", ""))
    return 0
