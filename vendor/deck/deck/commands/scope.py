"""deck scope: may this file be edited? which glob lets it in; protected or not

Tests that run it: COVERED_BY."""
import os  # noqa: F401

from deck.base import args as deck_args
from deck.base import core
from deck.base.extras import _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def scope(a, as_json):
    from deck.work import guard
    tid = _flag(a, "--task")
    s = core.state()
    t = core._task(s, tid) if tid else _task_or_active(s, [])
    rows = []
    for f in a:
        hit = next((g for g in t.get("paths") or [] if core.in_scope({"paths": [g]}, f, os.getcwd())), "")
        ok = core.in_scope(t, f, os.getcwd())
        prot = guard.protected([f], os.getcwd())
        rows.append({"file": f, "in_scope": ok and not prot, "glob": hit or ("(task has no paths)" if not t.get("paths") else ""),
                     "protected": prot})
    if as_json:
        _json(rows)
    for r in rows if not as_json else []:
        print(f"{'yes' if r['in_scope'] else 'NO ':<4} {r['file']}  " + (f"protected by {r['protected']}" if r["protected"]
              else f"via {r['glob']}" if r["glob"] else f"outside {t['id']} ({' '.join(t['paths'])})"))
    return 0 if all(r["in_scope"] for r in rows) else 1


run = scope
