"""deck ferment: a decision that rests before it is made (24 h)

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import core, store

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[TEXT [--hours H] | decide ID | drop ID]"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def ferment(a, as_json):
    import time as _t
    s = core.state()
    if a[:1] in (["decide"], ["drop"]) and len(a) > 1:
        x = next((y for y in s.get("drafts") or [] if y["id"].upper() == a[1].upper()), None)
        if not x:
            print(f"no draft {a[1]}")
            return 2
        if a[0] == "drop":
            print(core.change("draft_drop", fid=x["id"]))
            return 0
        if not core.expired(x["ripe"], store.now()) and store.now() < x["ripe"]:
            print(f"{x['id']} is still fermenting until {x['ripe']}: a decision made in a hurry is the one reopened")
            return 2
        task = core.active(s)
        print(core.change("decide", text=x["text"], why="fermented since " + x["t"][:16], who=_who(),
                          task=(task or {}).get("id", "")))
        core.change("draft_drop", fid=x["id"])
        return 0
    if a:
        hours = float(_flag(a, "--hours", 24))
        ripe = _t.strftime("%Y-%m-%d %H:%M:%S", _t.gmtime(_t.time() + hours * 3600))
        print(core.change("draft_add", text=" ".join(a), ripe=ripe, who=_who()))
        return 0
    now = store.now()
    rows = s.get("drafts") or []
    print("\n".join(f"{x['id']:>5} {'RIPE ' if now >= x['ripe'] else 'until ' + x['ripe'][5:16]}  {x['text']}" for x in rows)
          or "nothing fermenting (deck ferment TEXT [--hours H])")
    return 0


run = ferment
