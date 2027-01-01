"""deck savepoints: Max: step-done records the git commit; where step N stood

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import core, store
from deck.base.extras import _max_only, _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[on|off | ID]"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def savepoints(a, as_json):
    if a and a[0] in ("on", "off"):
        if _max_only("savepoints"):
            return 2
        cfg = store.config()
        if a[0] == "on":
            cfg["savepoints"] = True
        else:
            cfg.pop("savepoints", None)
        store.save_config(cfg)
        print("save points " + ("on: step-done records the git commit" if a[0] == "on" else "off"))
        return 0
    s = core.state()
    t = _task_or_active(s, a)
    rows = [{"step": i, "text": x["text"], "sha": x.get("sha", "")} for i, x in enumerate(t["steps"], 1) if x.get("sha")]
    if as_json:
        _json(rows)
        return 0
    for r in rows:
        print(f"{r['step']:>3}. {r['sha'][:12]}  {r['text'][:60]}")
    if not rows:
        print(f"{t['id']}: no save points" + ("" if store.config().get("savepoints") else " (the user: deck savepoints on)"))
    return 0


run = savepoints
