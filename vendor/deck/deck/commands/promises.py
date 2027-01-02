"""deck promises: commitments; the brief shows them when due or late

Its EXAMPLES are its test."""

from deck.base import args as deck_args
from deck.base import core, store

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "promises")]
COVERED_BY = ()


def promises(a, as_json):
    now = store.now()
    rows = sorted(core.state().get("promises") or [], key=lambda x: x["by"])
    if as_json:
        _json(rows)
        return 0
    print("\n".join(f"{x['id']:>5} by {x['by']}{' LATE' if core.expired(x['by'], now) else ''}  {x['text']}" for x in rows)
          or "no promises open")
    return 0


run = promises
