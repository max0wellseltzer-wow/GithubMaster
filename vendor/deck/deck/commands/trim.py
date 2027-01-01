"""deck trim: cut long shell output to head, tail and error lines before Claude reads it (on by default).

The whole output goes to DECK_HOME/out. Max's switch: a session cannot turn it off.
"""
from deck.run import runner
from deck.base import store

USAGE = "[on|off]"
JOB = "run"
EXAMPLES = [([], "trim ON"), (["off"], "trim off")]


def run(a: list, as_json: bool) -> int:
    cfg = store.config()
    if a:
        if runner.is_agent():
            print("deck trim: the user's switch; a session reads a cut output's whole file instead")
            return 2
        cfg["trim"] = a[0] == "on"
        store.save_config(cfg)
    on = cfg.get("trim", True) is not False
    print(f"trim {'ON: long shell output reaches Claude as head, tail and error lines; the whole goes to a file' if on else 'off'}")
    return 0
