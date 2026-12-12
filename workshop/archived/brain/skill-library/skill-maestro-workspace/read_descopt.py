"""Summarise the description optimizer's results.json: per iteration train/test pass counts, which should-trigger
queries never fired, and the best description."""
import json
import sys
from pathlib import Path

r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print({k: v for k, v in r.items() if k not in ("history", "best_description", "original_description")})
for h in r.get("history", []):
    tr, te = h.get("train_results", h.get("results", [])), h.get("test_results", [])
    def tally(rows):
        return f"{sum(x['pass'] for x in rows)}/{len(rows)}" if rows else "-"
    print(f"iteration {h.get('iteration')}: train {tally(tr)} test {tally(te)}")
    for x in tr + te:
        if x["should_trigger"] and not x["pass"]:
            print(f"   MISSED (rate {x['trigger_rate']}): {x['query'][:110]}")
        if not x["should_trigger"] and not x["pass"]:
            print(f"   FALSE FIRE (rate {x['trigger_rate']}): {x['query'][:110]}")
print("BEST:", (r.get("best_description") or "")[:900])
