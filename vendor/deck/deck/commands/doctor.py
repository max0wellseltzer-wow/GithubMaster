"""deck doctor: health check of this Deck: files, strings, flows, tasks, link, hooks, GithubMaster

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py', 'tests/test_xbreed3.py')


def doctor(a, as_json):
    from deck.fix import doctor as dr
    rows = dr.checks(link=not _bool(a, "--no-link"))
    if not _bool(a, "--no-ghm"):
        rows += dr.ghm()
    if as_json:
        _json([{"level": l, "what": w, "fix": f} for l, w, f in rows])
    else:
        print(dr.text(rows))
    return 1 if any(l == "FAIL" for l, _, _ in rows) else 0


run = doctor
