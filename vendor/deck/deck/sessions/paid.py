"""The ideas that start paid workers or hold back budget. Each is OFF until Max turns it on (`deck paid on NAME`), so
nothing here spends on its own.

  understudy  a new standby reads the active task's card first (one request each), so it starts already briefed (#112)
  crossdock   `deck pool run TEXT --after WID`: the task waits for that worker and starts with its result (#174)
  symbiosis   `deck pool run TEXT --pair`: a cheap reader worker gathers the facts, then the writer starts from them (#36)
  reorder     keep as many warm standbys as there are ready tasks, at most `reorder_max` (default 2) (#179)
  gateway     `deck router serve`: asks the local model cannot take go to Claude (`claude -p`) (semantic routing)
"""
import json

from deck.base import store

NAMES = {
    "understudy": "a new standby reads the active task's card first (one request each)",
    "crossdock": "pool run --after WID: the task starts from that worker's result",
    "symbiosis": "pool run --pair: a cheap reader gathers facts, then the writer starts",
    "reorder": "warm standbys = ready tasks (at most reorder_max, default 2)",
    "gateway": "deck router serve: asks the local model cannot take go to Claude",
}
READER = "haiku"  # symbiosis: the reader's model unless config symbiosis_reader names another
READ_ONLY = ("READ ONLY. Change nothing. Gather the files, lines and facts a second worker needs for the task below, "
             "and reply with a short brief of them (paths with line numbers, no advice).\nTASK: ")


def on(name: str) -> bool:
    return name in (store.config().get("paid") or [])


def reorder_n(s: dict) -> int:
    """Reorder point: the standbys to keep warm, one per ready (todo) task, at most reorder_max."""
    if not on("reorder"):
        return 0
    ready = sum(1 for t in s.get("tasks", []) if t.get("status") == "todo")
    return min(ready, int(store.config().get("reorder_max") or 2))


def docked(result: str, text: str) -> str:
    """Cross-docking: the earlier worker's result goes in front of the next task."""
    return f"FROM THE WORKER BEFORE YOU (use it; do not redo it):\n{result[-3000:]}\n\n{text}"


def _max_only() -> str:
    from deck.run import runner
    return "The user's switch only: it decides what spends" if runner.is_agent() else ""


def cli(a: list, as_json: bool) -> int:
    """deck paid [on|off NAME]: the paid ideas and which are on."""
    cfg = store.config()
    have = list(cfg.get("paid") or [])
    if len(a) >= 2 and a[0] in ("on", "off"):
        if a[1] not in NAMES:
            print(f"deck paid: no idea {a[1]!r}. Have: {', '.join(NAMES)}")
            return 2
        why = _max_only()
        if why:
            print("deck paid: " + why)
            return 2
        have = [x for x in have if x != a[1]] + ([a[1]] if a[0] == "on" else [])
        cfg["paid"] = have
        store.save_config(cfg)
    if as_json:
        print(json.dumps({k: k in have for k in NAMES}))
        return 0
    for k, v in NAMES.items():
        print(f"{'ON ' if k in have else 'off'} {k:11} {v}")
    print("turn one on: deck paid on NAME   (all are off until the user turns them on)")
    return 0


HELP = """ paid [on|off NAME]             the user: the ideas that start paid workers (understudy, crossdock, symbiosis,
                                reorder, gateway); every one is off until turned on
"""

COMMANDS = {"paid": cli}
