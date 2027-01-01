"""deck autorun: let sessions run safe strings (`deck run NAME`) with no prompt."""
from deck.base import store

USAGE = "on|off"
JOB = "run"
EXAMPLES = [([], "autorun off"), (["on"], "autorun ON")]


def run(a: list, as_json: bool) -> int:
    cfg = store.config()
    if a:
        cfg["autorun"] = a[0] == "on"
        store.save_config(cfg)
    print(f"autorun {'ON: sessions run safe strings with no permission prompt' if cfg.get('autorun') else 'off'}")
    return 0
