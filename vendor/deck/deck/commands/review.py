"""deck review: spaced re-checking: is a note still true?

Tests that run it: COVERED_BY."""
import json  # noqa: F401

from deck.base import args as deck_args
from deck.base import core
from deck.run import runner

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def review(a, as_json):
    from deck.remember import review as rv
    s = core.state()
    if not a:
        rows = rv.due(s)
        if as_json:
            _json([{"key": k, "overdue_days": d, "box": b} for d, k, b in rows])
            return 0
        for d, k, b in rows:
            print(f"box {b} +{d:g}d  {k}: {' '.join(s['notes'][k]['text'].split())[:100]}")
        print("is each still true? deck review KEY ok | stale [NEW TEXT] | gone" if rows else "no note is due for a check")
        return 0
    key, verdict = a[0], (a[1] if len(a) > 1 else "")
    if key not in s["notes"]:
        print(f"no note {key}")
        return 2
    if verdict not in ("ok", "stale", "gone"):
        print("deck review KEY ok | stale [NEW TEXT] | gone")
        return 2
    if key.startswith("decision-") and verdict != "ok" and runner.is_agent():  # as deck note and deck unnote refuse it
        print("deck: a decision is not reopened by a session; only the user changes one")
        return 3
    if verdict == "ok":
        box = rv.mark(key, "ok")
        print(f"{key} checked: next check in {rv.DAYS[box]} days")
        if "stale" in (s["notes"][key].get("tags") or []):
            core.change("note_tag", key=key, remove=["stale"])
    elif verdict == "stale":
        rv.mark(key, "stale")
        new = " ".join(a[2:])
        print(core.change("note_set", key=key, text=new) if new else core.change("note_tag", key=key, add=["stale"]))
    else:
        from deck.remember import memory
        rv.mark(key, "stale")
        print(core.change("note_tag", key=key, add=[memory.ARCHIVED]))
    return 0


run = review
