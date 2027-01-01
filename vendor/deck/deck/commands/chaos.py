"""deck chaos: break things in a throwaway DECK_HOME; check every hook still fails open

Retired in PR 78 as never run by a session, but CI runs it (.github/workflows/tests.yml, both jobs) and README
cites it: back on 2026-12-07, when `python -m deck chaos` answered "unknown command" (exit 2) and so failed CI."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["--quick"], "failed open")]
COVERED_BY = ()


def chaos(a, as_json):
    from deck.see import insight
    rows = insight.chaos(quick=_bool(a, "--quick"))
    bad = [r for r in rows if not r[2]]
    if as_json:
        _json([{"scenario": s_, "event": e, "ok": o, "why": w} for s_, e, o, w in rows])
    else:
        for s_, e, o, w in bad:
            print(f"FAIL {s_} / {e}: {w}")
        print(f"chaos: {len(rows) - len(bad)}/{len(rows)} hook runs failed open as they should")
    return 1 if bad else 0


run = chaos
