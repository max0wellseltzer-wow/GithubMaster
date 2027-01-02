"""deck tell: who holds each repo's slot (deep work: edits, shell writes, git moves); an instruction given mid-response once SID holds it; pass it on

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py', 'tests/test_mail.py')


def run(a: list, as_json: bool) -> int:
    try:
        out = live.call("tell", to=a[0], text=args.signed(" ".join(a[1:])), wait_ms=3000)
    except OSError:
        out = {"code": 2}
    if out.get("code") and len(a) > 1:  # not in this live link (a cloud session, no tunnel): the shared state
        out = {"text": c("mail_add", sid=a[0], text=" ".join(a[1:]), who=_who())}
    p(out.get("text", ""))
    return int(out.get("code", 0))
