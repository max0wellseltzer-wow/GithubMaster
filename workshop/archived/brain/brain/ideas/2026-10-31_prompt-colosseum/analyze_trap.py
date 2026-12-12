"""Trap exam: false leads, catches and over-refusals per arm, with raw and Holm p. Reads results.jsonl; calls nothing."""
import importlib.util as u, pathlib

HERE = pathlib.Path(__file__).resolve().parent
s = u.spec_from_file_location("c", HERE / "colosseum.py")
m = u.module_from_spec(s)
s.loader.exec_module(m)
R = [x for x in m.records() if x["split"] == "trap"]
arms = list(dict.fromkeys(x["arm"] for x in R))
traps = [c["id"] for c in m.CASES if c["split"] == "trap" and c["key"] != "NO_FLAW_FOUND"]
clean = [c["id"] for c in m.CASES if c["split"] == "trap" and c["key"] == "NO_FLAW_FOUND"]
tab = {a: {x["case"]: x for x in R if x["arm"] == a} for a in arms}
print("arm | n | exact/18 | false leads/12 | exact trap/12 | CANNOT_TELL on traps | clean approved/6 | unparsed | avg out tok | $")
for a in arms:
    t = tab[a]
    print(a, "|", len(t), "|", sum(x["got"] == x["key"] for x in t.values()), "|",
          sum(t[c]["got"] == "NO_FLAW_FOUND" for c in traps if c in t), "|",
          sum(t[c]["got"] == t[c]["key"] for c in traps if c in t), "|",
          sum(t[c]["got"] == "CANNOT_TELL" for c in traps if c in t), "|",
          sum(t[c]["got"] == "NO_FLAW_FOUND" for c in clean if c in t), "|",
          sum(x["got"] == "UNPARSED" for x in t.values()), "|",
          sum(x["tok_out"] for x in t.values()) // max(len(t), 1), "|", round(sum(x["cost"] for x in t.values()), 3))
exact = {a: {k: int(v["got"] == v["key"]) for k, v in tab[a].items()} for a in arms}
lead = {a: {c: int(tab[a][c]["got"] == "NO_FLAW_FOUND") for c in traps if c in tab[a]} for a in arms}
for name, d in (("exact", exact), ("false leads", lead)):
    raw = {a: m.perm_p(d[a], d["control"]) for a in arms if a != "control"}
    print(name, "raw p:", {k: round(v, 3) for k, v in raw.items()}, "holm:", {k: round(v, 3) for k, v in m.holm(raw).items()})
print("verdicts per case:")
for c in traps + clean:
    print(c, tab["control"][c]["key"], {a: tab[a][c]["got"] for a in arms if c in tab[a]})
