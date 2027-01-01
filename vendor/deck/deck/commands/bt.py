"""deck bt: behavior trees (deck/trees/): strings with fallbacks, retries, conditions

Tests that run it: COVERED_BY."""
import json  # noqa: F401

from deck.base import args as deck_args
from deck.base import people
from deck.run import runner

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_cmd_bt.py',)


def bt_(a, as_json):
    """deck bt: list trees; deck bt NAME [--dry] [K=V]...: run one; deck bt check: find broken trees."""
    from deck.step import bt
    if not a or a[0] == "check":
        trees, bad = bt.all_trees(), 0
        for k, v in trees.items():
            why = [v["broken"]] if v.get("broken") else bt.problems(v.get("tree"))
            bad += bool(why)
            if as_json:
                continue
            print(f"{k:<16} {'BROKEN ' + why[0] if why else v.get('about', '')}")
        if as_json:
            print(json.dumps({k: {"about": v.get("about", ""), "file": v["file"]} for k, v in trees.items()}))
        elif not trees:
            print("no trees (add TOML files to deck/trees/ or DECK_HOME/trees/)")
        return 1 if bad else 0
    name, dry = a[0], _bool(a, "--dry")
    args = dict(x.split("=", 1) for x in a[1:] if "=" in x and not x.startswith("--"))
    by = ("claude " + _sid()[:8]) if runner.is_agent() else people.me()
    st = bt.run(name, dry=dry, by=by, args=args)
    print(f"tree {name}: {st.upper()}" + ("  (dry: strings not run)" if dry else ""))
    return {"ok": 0, "queued": 3}.get(st, 1)


run = bt_
