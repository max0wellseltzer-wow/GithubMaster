"""Re-stamp cards/tested.jsonl for the skills fixed on 2026-10-24: verdict partial -> works where the survey's named
fault was fixed with a selftest case, and a `retest` line quoting the evidence (the selftest's last line, run today)."""
import json, sys, time
from pathlib import Path
TESTED = Path.home() / ".claude" / "skills" / "skill-maestro" / "cards" / "tested.jsonl"
EV = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
FAULT = {  # the survey's named fault, as fixed today (MAESTRO_16_STEPS_2026-10-24.md step 4; agents A/B/C)
 "blind-men-elephant": "JSON input and --kind items", "cartogram": "CSV input", "crowd-view": "inline values",
 "fisheye": "inline values", "outside-view": "inline values", "nightly-catchup-eta": "no CAUGHT UP line",
 "triangle-taste": "binomial overflow (log-space binom_sf)", "db-replication-ledger": "LAGGING read as AHEAD",
 "freeze-frame": "crash on the real record", "golden-rule": "negated consent", "beginner-steps": "fallback-line regex",
 "autotrade-start": "empty TO header line", "tree-status": "footer named the wrong files",
 "survivorship-view": "fat-tail fallback", "finish-everything": "ask key normalisation", "memory-prune": "packed index lines",
 "plan-closure": "590 s timeout -> 37 s (git ls-tree / cat-file --batch)", "logistic-growth": "'no logistic fit' verdict",
 "paper-only": "POST /orders is HIGH and gates", "rashomon": "value conflicts", "lace-cycle": "column-form cards",
 "redaction": "cp1252 console crash", "venture-kill-clock": "cp1252 console crash", "attention-residue": "cp1252 console crash",
 "staged-secret-scan": "abfss:// URL authority read as an e-mail",
}
rows = [json.loads(ln) for ln in TESTED.read_text(encoding="utf-8").splitlines() if ln.strip()]
by = {r["name"]: r for r in rows}
stamp = time.strftime("%Y-%m-%d")
changed = 0
for name, fault in FAULT.items():
    r, e = by.get(name), EV.get(name) or {}
    if not r or e.get("status") != "PASS":
        print(f"SKIP {name}: card {bool(r)} selftest {e.get('status')}"); continue
    was = r["verdict"]
    r["retest"] = f"{stamp} fixed: {fault}; selftest PASS ({e['script']}): {e['last'][:120]}"
    if was == "partial":
        r["verdict"] = "works"
        r["survey_verdict"] = was                 # the survey's own word is kept beside the retest
    changed += 1
    print(f"{name:<24} {was:>8} -> {r['verdict']:<6} | {r['retest'][:90]}")
TESTED.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
import collections
print(f"tested.jsonl: {changed} cards re-stamped; verdicts now {dict(collections.Counter(r['verdict'] for r in rows))}; "
      f"{sum(1 for r in rows if r.get('retest'))} carry a retest")
