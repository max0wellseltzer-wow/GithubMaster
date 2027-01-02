"""deck halflife: Max: memory decay per tag (decisions slow, gotchas fast)

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[TAG DAYS | TAG off]"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def halflife(a, as_json):
    cfg = store.config()
    by = dict(cfg.get("memory_half_life_by_tag") or {})
    if len(a) >= 2:
        if _max_only("halflife"):
            return 2
        if a[1] == "off":
            by.pop(a[0], None)
        else:
            by[a[0]] = float(a[1])
        cfg["memory_half_life_by_tag"] = by
        store.save_config(cfg)
    print(f"memory half-life: {cfg.get('memory_half_life_days', 45)} days" +
          ("; by tag: " + ", ".join(f"{k} {v:g}" for k, v in sorted(by.items())) if by else ""))
    return 0


run = halflife
