"""E31 diagnostic (POST-HOC, labelled, not pre-registered): where does the bleed come from? Teach as E31 does, then
score the 36 control tasks on (a) the full taught ledger, (b) the same ledger with every RATE/READ row removed (only
the SCORE rows' global 'chosen' counts remain). If (b) moves as many control tasks as (a), the bleed is the novelty
term, not the ratings. Writes e31_diag.json."""
import json
import sys
from pathlib import Path

sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e31_qrecord as E  # noqa: E402  (runs E31 once more on import and leaves its taught ledger at E.d)

full = E.d / "ledger.jsonl"
only_scores = E.B.WORK / "scores_only"
only_scores.mkdir(exist_ok=True)
rows = [ln for ln in full.read_text(encoding="utf-8").splitlines() if ln.strip()]
(only_scores / "ledger.jsonl").write_text("\n".join(ln for ln in rows if json.loads(ln).get("kind") == "SCORE") + "\n",
                                          encoding="utf-8")
_, _, c_scores = E.on(only_scores, E.control)
moved_full = sum(x != y for x, y in zip(E.c0, E.c1))
moved_scores = sum(x != y for x, y in zip(E.c0, c_scores))
out = {"label": "POST-HOC diagnostic", "moved_full_ledger": moved_full, "moved_scores_only": moved_scores,
       "reading": "bleed is the global novelty (chosen) count" if moved_scores >= moved_full - 2 else
       "bleed is mostly the ratings"}
print("E31-DIAG", json.dumps(out))
(HERE / "e31_diag.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
