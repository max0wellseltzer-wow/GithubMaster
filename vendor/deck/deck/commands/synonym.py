"""deck synonym: Max: one tag name per idea (note --tag ALIAS saves TAG)

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[ALIAS TAG | ALIAS --off]"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def synonym(a, as_json):
    cfg = store.config()
    syn = dict(cfg.get("tag_synonyms") or {})
    if len(a) >= 2:
        if _max_only("synonym"):
            return 2
        if a[1] == "--off":
            syn.pop(a[0], None)
        else:
            syn[a[0]] = a[1]
        cfg["tag_synonyms"] = syn
        store.save_config(cfg)
    print("\n".join(f"{k} -> {v}" for k, v in sorted(syn.items())) or "no tag synonyms (deck synonym ALIAS TAG)")
    return 0


run = synonym
