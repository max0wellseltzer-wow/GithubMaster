"""Build the job gate's exam from round one: pairs a reviewer called false kills (different job) or true duplicates (same job).
Writes gate_exam/pairs.jsonl (blind, shuffled) and gate_exam/key.json. The reviewer judged from short text, so the key is imperfect."""
import json, pathlib, random, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
OUT = HERE / "gate_exam"
OUT.mkdir(exist_ok=True)
rep = (ROOT / "brain/library/memory-vein/reports/library_gaps.md").read_text(encoding="utf8").replace("&gt;", ">")
sec = rep[rep.index("## 4. Kill log"):]
a = sec.index("**True duplicates")
b = sec.index("**Duplicates, wrong target")
c = sec.index("**Not job verdicts")
PAIR = re.compile(r"([a-z0-9][a-z0-9-]+)(?:, ([a-z0-9][a-z0-9-]+))? -> ([a-z0-9][a-z0-9-]+)")


def pairs(text):
    out = []
    for m in PAIR.finditer(text):
        for n in (m.group(1), m.group(2)):
            if n:
                out.append((n, m.group(3)))
    return out


neg = pairs(sec[:a])
pos = pairs(sec[a:b]) + pairs(sec[b:c])
rows = json.loads((ROOT / "brain/ideas/2026-11-01_protocol-skills/gate_report.json").read_text(encoding="utf8"))
cand = {r["name"]: r for r in rows}


def target_text(n):
    for base in (LIB, ROOT / "skills-archive"):
        p = base / n / "SKILL.md"
        if p.exists():
            t = p.read_text(encoding="utf8", errors="replace")
            t = re.sub(r"^---.*?---\s*", lambda m: " ".join(re.findall(r"description:\s*(.+)", m.group(0))) + "\n", t, flags=re.S)
            return " ".join(t.split())[:900]
    return None


items, key, skipped = [], {}, []
for label, group in (("DIFFERENT", neg), ("SAME", pos)):
    for name, target in group:
        c, t = cand.get(name), target_text(target)
        if not c or not t:
            skipped.append((name, target))
            continue
        items.append(dict(a=" ".join((c["d"] + " " + " ".join(c["steps"])).split())[:900], b=t, _label=label, _names=[name, target]))
random.Random(7).shuffle(items)
with (OUT / "pairs.jsonl").open("w", encoding="utf8", newline="\n") as f:
    for i, it in enumerate(items, 1):
        split = "dev" if i % 2 else "holdout"
        key[str(i)] = dict(label=it["_label"], split=split, names=it["_names"])
        f.write(json.dumps(dict(id=i, a=it["a"], b=it["b"])) + "\n")
(OUT / "key.json").write_text(json.dumps(key, indent=0), encoding="utf8")
print("pairs", len(items), "different", sum(v["label"] == "DIFFERENT" for v in key.values()), "same", sum(v["label"] == "SAME" for v in key.values()), "skipped", len(skipped), skipped[:8])
