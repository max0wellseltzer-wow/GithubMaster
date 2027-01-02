"""deck slot: who holds each repo's slot (deep work: edits, shell writes, git moves); an instruction given mid-response once SID holds it; pass it on

Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "live link")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    got = live.call("state", wait_ms=3000).get("state", {})
    if as_json:
        _json(got)
    else:
        for ln in live.slot_lines(got):
            p(ln)
        for k, v in sorted(got.get("sessions", {}).items(), key=lambda kv: -(kv[1].get("seen") or 0)):
            p(f"  {k[:8]} {v.get('state', ''):7} {(v.get('ctx') or 0) // 1000:>4}k"
              + (" BLOATED" if v.get("bloated") else "") + (f" inbox:{got['inbox'][k]}" if got.get("inbox", {}).get(k) else "")
              + (f" ({v['rent_top']})" if v.get("rent_top") else ""))
    return 0
