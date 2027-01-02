"""deck notam: a notice every brief shows until it expires (default 24 h)

Tests that run it: COVERED_BY."""
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, store

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def notam(a, as_json):
    off = _flag(a, "--off")
    if off:
        print(core.change("notam_del", nid=off))
        return 0
    if not a:
        now = store.now()
        live_ = [n for n in core.state().get("notams") or [] if not core.expired(n["until"], now)]
        print("\n".join(f"{n['id']} until {n['until']} ({n['who']}): {n['text']}" for n in live_) or "no NOTAMs")
        return 0
    hours = float(_flag(a, "--hours", 24))
    until = _t.strftime("%Y-%m-%d %H:%M:%S", _t.gmtime(_t.time() + hours * 3600))
    print(core.change("notam_add", text=" ".join(a), until=until, who=_who()))
    return 0


run = notam
