"""deck flow: reusable workflows: the steps a kind of task goes through (task add --flow F --size small|large drops the other size's steps); flow tune NAME learns from its done tasks

Moved unchanged from deck/base/cli.py's dispatch. Its EXAMPLES are its test."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = "NAME | tune NAME [--apply] [--min N] [--json]"
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["feature"], "Build a feature"), (["tune", "feature"], "done task(s) from flow feature")]
COVERED_BY = ()


def _tune(a: list, as_json: bool) -> int:
    from deck.work import flowtune
    go = _bool(a, "--apply")
    mn = int(_flag(a, "--min", flowtune.MIN_TASKS) or flowtune.MIN_TASKS)
    if not a:
        p("deck flow tune NAME [--apply] [--min N]")
        return 1
    r = flowtune.study(core.state(), a[0])
    prop = flowtune.propose(r, min_tasks=mn)
    if as_json:
        _json({"flow": r["flow"], "tasks": r["tasks"], "steps": {k: v for k, v in r["per"].items()},
               "added": list(r["added"].values()), "drop": prop["drop"], "add": prop["add"], "why": prop["why"]})
        return 0
    p(f"flow {r['flow']}: {r['tasks']} done task(s)")
    for st, k in zip(r["steps"], r["keys"]):
        v = r["per"][k]
        p(f"  {'DROP ' if k in prop['drop'] else '     '}{flowtune._text(st)[:70]}  (in {v['had']}, left open {v['open']})")
    for x in sorted(r["added"].values(), key=lambda x: -x["tasks"]):
        p(f"  {'ADD  ' if x in prop['add'] else 'extra'}{x['text'][:70]}  (added in {x['tasks']}, ticked {x['done']})")
    if prop["why"]:
        p("no change proposed: " + prop["why"])
        return 0
    if not prop["drop"] and not prop["add"]:
        p("no change proposed: every step is used and no added step recurs")
        return 0
    if go:
        p(flowtune.apply(r["flow"], flowtune.new_steps(r, prop)))
    else:
        p("deck flow tune " + r["flow"] + " --apply writes it (this machine's copy; the old one is kept)")
    return 0


def run(a: list, as_json: bool) -> int:
    if a[:1] == ["tune"]:
        return _tune(a[1:], as_json)
    f = flows.get(a[0])
    p(f.get("about", ""))
    for i, x in enumerate(f.get("steps", []), 1):
        p(f"{i}. " + (x.get("text", "") + "".join(f"  [{k} {x[k]}]" for k in ("run", "fallback", "when", "tree") if x.get(k))
                      if isinstance(x, dict) else str(x)))
    return 0
