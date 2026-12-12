"""Where the errors fall on the first exam, and what evolution wrote. Reads results.jsonl; calls nothing."""
import collections as C, importlib.util as u, json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
s = u.spec_from_file_location("c", HERE / "colosseum.py")
m = u.module_from_spec(s)
s.loader.exec_module(m)
R = m.records()
for t in ("dev", "holdout"):
    r = [x for x in R if x["tag"] in ("run", "evolve") and x["split"] == t]
    print(t, "errors (key, got):", C.Counter((x["key"], x["got"]) for x in r if x["got"] != x["key"]).most_common())
    print("  wrong per case:", C.Counter(x["case"] for x in r if x["got"] != x["key"]).most_common())
    for a in ("control", "permission", "playoff_g2"):
        print(f"  {a} wrong:", [(x["case"], x["got"]) for x in r if x["arm"] == a and x["got"] != x["key"]])
h = {a: {x["case"]: int(x["got"] == x["key"]) for x in R if x["tag"] == "run" and x["split"] == "holdout" and x["arm"] == a} for a in ("control", "playoff_g2")}
print("raw p, g2 vs control on holdout:", round(m.perm_p(h["playoff_g2"], h["control"]), 3))
for n in ("playoff_g1", "playoff_g2"):
    print(n)
    for i, l in enumerate(json.loads((HERE / f"{n}.json").read_text(encoding="utf8"))):
        print(f"  L{i + 1}: {l}")
