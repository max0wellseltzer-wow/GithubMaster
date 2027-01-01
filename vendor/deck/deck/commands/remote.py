"""deck remote: share state between desktop and cloud

Moved from deck/base/cli.py's dispatch. Its EXAMPLES are its test. `set OWNER/REPO --merge` joins two stores
(store.join_remote)."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["off"], "remote off"), ([], "no remote"), (["show"], "no remote")]
COVERED_BY = ()


def run(a: list, as_json: bool) -> int:
    cfg = store.config()
    sub = a[0] if a else "show"  # no word: show it (it raised IndexError before)
    if sub == "set":
        r = {"repo": a[1], "branch": _flag(a, "--branch", "deck-state"), "path": "deck/state.json"}
        err = store.ensure_branch(r)
        if err:
            p(f"remote: {err}")
            return 2
        code, said = store.join_remote(r, "--merge" in a)  # both sides hold work: nothing changes until --merge
        if code:
            p(f"remote: {said}")
            return 2 if code == 2 else 1
        cfg["remote"] = r
        store.save_config(cfg)
        p(f"remote: {r['repo']}@{r['branch']}; " + (said or core.sync()))
    elif sub == "off":
        cfg.pop("remote", None)
        store.save_config(cfg)
        p("remote off: state stays on this machine")
    else:
        p(json.dumps(cfg["remote"]) if cfg.get("remote") else "no remote")
    return 0
