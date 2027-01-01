"""deck decisions: a closed decision, append-only: it reaches the card of matching work and is never reopened (Max only: decide --revoke ID WHY)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py', 'tests/test_xbreed2.py')


def run(a: list, as_json: bool) -> int:
    s = core.state()
    show_all = "--all" in a
    for d in s.get("decisions", []):
        if show_all or not d.get("revoked"):
            p(f"{d['id']} {d['t'][:10]} {d['who']}: {d['text']}" + (f" (why: {d['why']})" if d.get("why") else "")
              + ((" [EXPIRED " + d["until"] + ": up for renewal]" if core.expired(d["until"], store.now())
                  else f" [until {d['until']}]") if d.get("until") else "")
              + (f" [REVOKED: {d['revoked']['why']}]" if d.get("revoked") else ""))
    for k, v in sorted(s["notes"].items()):  # decisions from before the log
        if "decision" in v.get("tags", []):
            p(f"{k[9:]}: {v['text']}")
    return 0
