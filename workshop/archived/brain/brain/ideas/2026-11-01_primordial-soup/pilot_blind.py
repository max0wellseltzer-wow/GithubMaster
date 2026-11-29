"""Shuffle pilot candidates, strip arm, reactor, cell and parents, add finder matches, and write batches and a hidden key."""
import importlib.util as u, json, pathlib, random, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
P = HERE / "pilot"
s = u.spec_from_file_location("find", ROOT / ".claude/skills/librarian/find.py")
F = u.module_from_spec(s)
s.loader.exec_module(F)
docs = F.load_index()
cells = {}
for w in (0, 1):
    for c in json.loads((P / f"cells_B{w}.json").read_text(encoding="utf8")):
        cells[c["cell"]] = c
items = []
for f in sorted(P.glob("raw_*.txt")):
    arm = f.stem[4]
    for b in re.split(r"^=== ", f.read_text(encoding="utf8"), flags=re.M)[1:]:
        name, _, rest = b.partition("\n")
        L = [x.rstrip() for x in rest.strip().split("\n")]
        d = next((x[3:].strip() for x in L if x.startswith("D: ")), "")
        cell = next((x[3:].strip() for x in L if x.startswith("C: ")), "")
        par = next((x[3:].strip() for x in L if x.startswith("P: ")), "")
        steps = [x for x in L if re.match(r"\d+\. ", x)]
        items.append(dict(name=name.strip(), arm=arm, cell=cell, d=d, p=par, steps=steps, reactor=cells.get(cell, {}).get("reactor", "round-one")))
print("items", len(items), {a: sum(i["arm"] == a for i in items) for a in "AB"})
random.Random(7).shuffle(items)
(P / "batches").mkdir(exist_ok=True)


def text_of(d):
    return " ".join((d["desc"]).split())[:300]


rows = []
for i, it in enumerate(items, 1):
    it["bid"] = i
    ms = [d for _, d in F.rank(it["d"] + " " + it["name"].replace("-", " "), docs)][:3]
    rows.append(dict(id=i, a=" ".join((it["d"] + " " + " ".join(it["steps"])).split())[:900], matches=[dict(name=m["name"], b=text_of(m)) for m in ms]))
for j in range(0, len(rows), 25):
    with (P / "batches" / f"{j // 25}.jsonl").open("w", encoding="utf8", newline="\n") as f:
        for r in rows[j:j + 25]:
            f.write(json.dumps(r) + "\n")
(P / "key_hidden.json").write_text(json.dumps(items), encoding="utf8")
print("batches", (len(rows) + 24) // 25)
