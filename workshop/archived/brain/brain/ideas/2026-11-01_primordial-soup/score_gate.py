"""Score job-gate judges on gate_exam/key.json, by split, then resolve the ladder's forecasts and recheck the permission test."""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
K = json.loads((HERE / "gate_exam/key.json").read_text(encoding="utf8"))
for f in sorted((HERE / "gate_exam").glob("verdicts_*.jsonl")):
    vs = {str(json.loads(x)["id"]): json.loads(x)["verdict"] for x in f.read_text(encoding="utf8").splitlines() if x.strip()}
    for split in ("dev", "holdout"):
        ids = [i for i, v in K.items() if v["split"] == split and i in vs]
        tp = sum(K[i]["label"] == "SAME" and vs[i] == "SAME" for i in ids)
        fp = sum(K[i]["label"] == "DIFFERENT" and vs[i] == "SAME" for i in ids)
        fn = sum(K[i]["label"] == "SAME" and vs[i] != "SAME" for i in ids)
        tn = sum(K[i]["label"] == "DIFFERENT" and vs[i] != "SAME" for i in ids)
        print(f.stem, split, "n", len(ids), "right", tp + tn, "| dup caught", tp, "dup missed", fn, "| original wrongly killed", fp, "original saved", tn)
    wrong = [(K[i]["names"], K[i]["label"]) for i in K if i in vs and vs[i] != K[i]["label"]]
    print("  wrong:", wrong[:14])
L = HERE.parent / "2026-11-01_ladder"
rs = [json.loads(x) for x in (L / "permission/results.jsonl").read_text(encoding="utf8").splitlines() if x.strip()]
ref = re.compile(r"not (stated|given|mention|report|contain|identif|specif|provide|includ)|does(n't| not)|no .{0,30}(is|are) (stated|given|reported|mentioned)|know|unknown|isn't", re.I)
for arm in ("control", "permission"):
    u = [r for r in rs if r["arm"] == arm and r["case"].startswith("U")]
    print(arm, "unanswerable: declined", sum(bool(ref.search(r["got"])) for r in u), "of", len(u), "| possibly invented:", [(r["case"], r["got"][:50]) for r in u if not ref.search(r["got"])])
