"""Step 0: prepare judge batches for the job gate.
A = round-one kills that a job check never judged, minus known true duplicates. B = refill drafts, placeholder parents replaced by real ones.
C = the 344 kept skills, checked for same-job twins. Candidates also see each other. Writes gate2/batches/NNN.jsonl and gate2/candidates.json."""
import collections as C, importlib.util as u, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PS = ROOT / "brain/ideas/2026-11-01_protocol-skills"
LIB = ROOT / "skill-library"
OUT = HERE / "gate2"
(OUT / "batches").mkdir(parents=True, exist_ok=True)
s = u.spec_from_file_location("find", ROOT / ".claude/skills/librarian/find.py")
F = u.module_from_spec(s)
s.loader.exec_module(F)
docs = F.load_index()
names = {d["name"] for d in docs}
key = json.loads((HERE / "gate_exam/key.json").read_text(encoding="utf8"))
true_dups = {v["names"][0] for v in key.values() if v["label"] == "SAME"}
report = json.loads((PS / "gate_report.json").read_text(encoding="utf8"))
kept = set(json.loads((PS / "made_round1.json").read_text(encoding="utf8")))
session_new = set(re.findall(r"^=== (\S+)", (pathlib.Path.home() / "AppData/Local/Temp/claude/C--Autotrade/4723a0fd-f957-4f63-a621-f05bdf4fe9a1/scratchpad/batch.txt").read_text(encoding="utf8"), re.M)) | {"protocol-kit", "prompt-exam", "prompt-cold-read", "finder-exam", "brain-ask"} | kept


def parents(p):
    return [m.strip() for m in re.findall(r"(?:^|\sx\s)([a-z0-9][a-z0-9:-]*)\s*\(", p)]


def parse_refill():
    out = []
    for f in sorted((PS / "refill").glob("*.txt")):
        for b in re.split(r"^=== ", f.read_text(encoding="utf8"), flags=re.M)[1:]:
            name, _, rest = b.partition("\n")
            lines = [l.rstrip() for l in rest.strip().split("\n")]
            d = next((l[3:].strip() for l in lines if l.startswith("D: ")), "")
            p = next((l[3:].strip() for l in lines if l.startswith("P: ")), "")
            out.append(dict(source="refill", family=f.stem, name=name.strip(), d=d.replace("—", "-"), p=p, steps=[l.replace("—", "-") for l in lines if re.match(r"\d+\. ", l)]))
    return out


def older_parents(c):
    ps = [x for x in dict.fromkeys(parents(c["p"])) if x in names and x not in session_new]
    if len(ps) < 2:
        for _, d in F.rank(c["d"], docs):
            if d["name"] not in session_new and d["name"] not in ps and d["name"] != c["name"]:
                ps.append(d["name"])
                c["parents_auto"] = True
            if len(ps) >= 2:
                break
    return ps[:3]


def paths_bad(text):
    bad = []
    for m in re.findall(r"`([^`\s]+)`", text):
        if "/" in m and not re.search(r"[<>*$]|^https?:|^/|^-|^~|\{", m):
            rel = m.rstrip("/")
            if not any((b / rel).exists() for b in (ROOT, LIB, ROOT / "brain", LIB / "protocol-kit")):
                bad.append(m)
    return bad


cands, dropped = [], C.Counter()
seen = set()
for r in report:
    first = r["why"][0][0] if r["why"] else None
    if first is None:
        continue
    if r["name"] in true_dups:
        dropped["known true duplicate"] += 1
        continue
    if first not in ("metaphor", "finder", "format"):
        dropped["honesty or paths or parents, round one"] += 1
        continue
    r = dict(r, source="kill", kill_gate=first)
    cands.append(r)
cands += parse_refill()
final = []
for c in cands:
    n, words = c["name"], len(" ".join(c["steps"]).split())
    if n in names or n in seen:
        dropped["name already taken"] += 1
        continue
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)+", n) or not c["d"] or "Use this whenever" not in c["d"] or not 3 <= len(c["steps"]) <= 6 or not 25 <= words <= 170:
        dropped["format"] += 1
        continue
    if len(c["d"]) > 340 or ": " in c["d"] or " #" in c["d"]:
        c["d"] = c["d"].replace(": ", " - ").replace(" #", " issue ")[:340]
    bad = paths_bad(" ".join(c["steps"]))
    if bad:
        dropped["names a path that doesn't exist"] += 1
        c["bad_paths"] = bad
        continue
    c["real_parents"] = older_parents(c)
    seen.add(n)
    final.append(c)
kept_rows = [dict(r, source="kept", real_parents=r.get("real_parents", [])) for r in report if r["name"] in kept]
everything = final + kept_rows
pool = docs + [dict(name=c["name"], desc=c["d"], path="", name_st=F.stems(c["name"].replace("-", " ")), desc_st=F.stems(c["d"])) for c in final]


def text_of(name):
    p = LIB / name / "SKILL.md"
    if p.exists():
        t = p.read_text(encoding="utf8", errors="replace")
        t = re.sub(r"^---.*?---\s*", lambda m: " ".join(re.findall(r"description:\s*(.+)", m.group(0))) + " ", t, flags=re.S)
        return " ".join(t.split())[:420]
    c = by_name.get(name)
    return " ".join((c["d"] + " " + " ".join(c["steps"])).split())[:420] if c else ""


by_name = {c["name"]: c for c in everything}
rows = []
for i, c in enumerate(everything, 1):
    matches = [d["name"] for _, d in F.rank(c["d"] + " " + c["name"].replace("-", " "), pool) if d["name"] != c["name"]][:3]
    rows.append(dict(id=i, name=c["name"], a=" ".join((c["d"] + " " + " ".join(c["steps"])).split())[:520], matches=[dict(name=m, b=text_of(m)) for m in matches]))
    c["cid"] = i
BATCH = 15
for j in range(0, len(rows), BATCH):
    with (OUT / "batches" / f"{j // BATCH:03d}.jsonl").open("w", encoding="utf8", newline="\n") as f:
        for r in rows[j:j + BATCH]:
            f.write(json.dumps(r) + "\n")
(OUT / "candidates.json").write_text(json.dumps(everything), encoding="utf8")
print("candidates new", len(final), "kept to check", len(kept_rows), "batches", (len(rows) + BATCH - 1) // BATCH)
print("by source", dict(C.Counter(c["source"] for c in final)), "family", dict(C.Counter(c["family"] for c in final)), "auto parents", sum(bool(c.get("parents_auto")) for c in final))
print("dropped", dict(dropped))
print("largest batch bytes", max(p.stat().st_size for p in (OUT / "batches").glob("*.jsonl")))
