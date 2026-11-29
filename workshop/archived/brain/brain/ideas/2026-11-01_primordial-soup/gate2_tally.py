"""Tally the job gate's verdicts. Reads only; changes nothing in skill-library."""
import collections as C, json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
G = HERE / "gate2"
cands = json.loads((G / "candidates.json").read_text(encoding="utf8"))
V = {}
bad = 0
for f in sorted(G.glob("verdicts_*.jsonl")):
    for line in f.read_text(encoding="utf8").splitlines():
        if line.strip():
            try:
                d = json.loads(line)
                V[d["id"]] = d
            except ValueError:
                bad += 1
ids = {c["cid"] for c in cands}
print("candidates", len(cands), "distinct names", len({c["name"] for c in cands}), "verdicts", len(V), "missing", len(ids - set(V)), "unparsed lines", bad)


def passes(v):
    return v["verdict"] == "KEEP" and not v.get("generic") and (v.get("useful", 0) >= 2 or v.get("fascinating", 0) >= 3)


for src in ("kill", "refill", "kept"):
    rows = [c for c in cands if c["source"] == src and c["cid"] in V]
    vs = [V[c["cid"]] for c in rows]
    print(src, "n", len(rows), "duplicate", sum(v["verdict"] == "DUPLICATE" for v in vs), "generic", sum(bool(v.get("generic")) for v in vs),
          "pass", sum(passes(v) for v in vs), "useful", sorted(C.Counter(v.get("useful") for v in vs).items()), "fascinating", sorted(C.Counter(v.get("fascinating") for v in vs).items()))
    print("   pass by family", dict(C.Counter(c.get("family") for c in rows if passes(V[c["cid"]]))))
new = [c for c in cands if c["source"] != "kept" and c["cid"] in V and passes(V[c["cid"]])]
kept_ok = [c for c in cands if c["source"] == "kept" and c["cid"] in V and passes(V[c["cid"]])]
print("new passing", len(new), "kept passing", len(kept_ok), "total if applied", len(new) + len({c["name"] for c in kept_ok}))
names = {c["name"] for c in new}
mutual = [(c["name"], V[c["cid"]].get("of")) for c in cands if c["cid"] in V and V[c["cid"]]["verdict"] == "DUPLICATE" and V[c["cid"]].get("of") in {x["name"] for x in cands}]
print("duplicates whose target is also in this run", len(mutual), mutual[:10])
top = sorted((c for c in cands if c["cid"] in V and V[c["cid"]].get("fascinating", 0) >= 3 and V[c["cid"]]["verdict"] == "KEEP"), key=lambda c: -V[c["cid"]].get("useful", 0))
print("fascinating 3:", len(top), [c["name"] for c in top][:25])
print("sample why, kept failing:", [(c["name"], V[c["cid"]].get("why", "")[:50]) for c in cands if c["source"] == "kept" and c["cid"] in V and not passes(V[c["cid"]])][:8])
