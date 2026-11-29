"""List this run's kept skills for the verify sweep: pilot, gate rescue and soup. Prints the count."""
import json, pathlib

H = pathlib.Path(__file__).resolve().parent
names = []
P = H / "pilot/key_hidden.json"
names += [x["name"] for x in json.loads(P.read_text(encoding="utf8"))]
G = json.loads((H / "gate2/candidates.json").read_text(encoding="utf8"))
names += [c["name"] for c in G]
if (H / "ledger.jsonl").exists():
    names += [r["name"] for r in map(json.loads, (H / "ledger.jsonl").read_text(encoding="utf8").splitlines()) if r.get("fate") == "kept"]
lib = H.parents[2] / "skill-library"
names = [n for n in dict.fromkeys(names) if (lib / n / "SKILL.md").exists()]
(H / "verify_names.json").write_text(json.dumps(names), encoding="utf8")
print(len(names))
