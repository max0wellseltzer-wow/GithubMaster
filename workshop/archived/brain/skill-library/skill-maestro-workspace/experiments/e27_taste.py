"""E27 (pre-registered, PREREG Amendment 5): nine taste cases with predicted verdicts. Read-only on the subjects;
controls are written under a temp folder. Prints one line per case and the summary; writes results_e27.json."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", S / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SCR = Path(sys.argv[1])          # the folder holding rules.md (run 3d155303f8)
BLK = Path(sys.argv[2])          # blocks.md (the Blocks B-C cut of run 67d8232c4d)
PLAN = Path("C:/Autotrade/plans/PLAN.md")
DEC = Path("C:/Autotrade/DECISIONS.md")
W = Path(tempfile.mkdtemp(prefix="e27_"))
planted = W / "planted"
planted.mkdir()
(planted / "const.py").write_text("print('ok')\n", encoding="utf-8")
(planted / "vocab.py").write_text("import sys\nprint(sorted(set(open(sys.argv[1], encoding='utf-8').read().split())))\n",
                                  encoding="utf-8")
(planted / "lines.py").write_text("import sys\nL = open(sys.argv[1], encoding='utf-8').read().splitlines()\n"
                                  "print(len(L)); print([len(x.split()) for x in L])\n", encoding="utf-8")
BAD = {"SATURATED", "CONSTANT"}
CASES = [
    ("T1", ["python", str(S / "outsider-council" / "outsider_council.py"), "{subject}"], PLAN, lambda v: v in BAD),
    ("T2", ["python", str(S / "outsider-council" / "outsider_council.py"), "{subject}"], BLK, lambda v: v not in BAD),
    ("T3", ["python", str(S / "negative-space" / "negative_space.py"), "{subject}", "--opt", "domain=plan"], PLAN, lambda v: v in BAD),
    ("T4", ["python", str(S / "negative-space" / "negative_space.py"), "{subject}", "--opt", "domain=plan"], BLK,
     lambda v: v not in BAD),
    ("T5", ["python", str(planted / "const.py"), "{subject}"], BLK, lambda v: v == "CONSTANT"),
    ("T6", ["python", str(planted / "vocab.py"), "{subject}"], BLK, lambda v: v == "LEXICAL"),
    ("T7", ["python", str(planted / "lines.py"), "{subject}"], BLK, lambda v: v in ("STRUCTURAL", "READS_IT")),
    ("T8", ["python", str(S / "cross-cutting-check" / "cross_cutting.py"), "{subject}"], DEC, lambda v: v not in BAD),
    ("T9", ["python", str(S / "rules-binding-audit" / "rules_audit.py"), "{subject}"], SCR / "rules.md", lambda v: v not in BAD),
]
res, hits = {}, 0
for cid, cmd, subj, ok in CASES:
    r = m.taste(cmd, subj, W / cid)
    good = ok(r["verdict"])
    hits += good
    res[cid] = {"verdict": r["verdict"], "sims": r["sims"], "as_predicted": good}
    print(cid, r["verdict"], r["sims"], "as predicted" if good else "NOT as predicted", flush=True)
fa = [c for c in ("T2", "T4", "T6", "T7", "T8", "T9") if res[c]["verdict"] in BAD]
catch = [c for c in ("T1", "T3", "T5") if res[c]["verdict"] in BAD]
verdict = "PASS" if hits >= 8 else "FAIL"
print(f"E27 {verdict} {hits}/9 as predicted; false alarms {len(fa)}/6 {fa}; catches {len(catch)}/3 {catch}")
(HERE / "results_e27.json").write_text(json.dumps({"verdict": verdict, "hits": hits, "false_alarms": fa, "catches": catch,
                                                   "cases": res, "same_at": m.SAME_AT}, indent=1), encoding="utf-8")
