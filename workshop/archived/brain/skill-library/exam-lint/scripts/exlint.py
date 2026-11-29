"""Lint an exam folder. Usage: exlint.py DIR | exlint.py selftest"""
import collections as C, json, pathlib, re, sys, tempfile
def lint(d):
    d = pathlib.Path(d)
    cases = json.loads((d / "cases.json").read_text(encoding="utf8"))
    arms = json.loads((d / "arms.json").read_text(encoding="utf8"))
    out = []
    if "control" not in arms or arms["control"]:
        out.append("no empty control arm")
    for c in cases:
        if re.search(r"\b" + re.escape(c["key"].replace("_", " ")) + r"\b", c["text"].replace("_", " "), re.I):
            out.append(f"{c['id']}: its text contains its key")
        if c["text"] == "WRITE THE CASE":
            out.append(f"{c['id']}: not written")
    for t, n in C.Counter(c["text"] for c in cases).items():
        if n > 1 and t != "WRITE THE CASE":
            out.append(f"duplicate text x{n}: {t[:50]}")
    per = C.Counter((c["split"], c["key"]) for c in cases)
    if len(set(per.values())) > 1:
        out.append(f"unbalanced: {dict((str(k), v) for k, v in per.items())}")
    if len({c["split"] for c in cases}) < 2:
        out.append("only one split: nothing is held back")
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "arms.json").write_text("{}")
    (d / "cases.json").write_text(json.dumps([dict(id="1", split="dev", key="COST", text="a cost issue"), dict(id="2", split="dev", key="X", text="fine")]))
    r = lint(d)
    assert any("control" in x for x in r) and any("contains its key" in x for x in r) and any("one split" in x for x in r)
    print("selftest passed")
else:
    r = lint(a[0])
    print("\n".join(r) if r else "clean")
