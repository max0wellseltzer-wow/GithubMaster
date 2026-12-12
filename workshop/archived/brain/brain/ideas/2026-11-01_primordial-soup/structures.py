"""What structures the soup has formed, measured from its own files. Reads only; writes nothing.

  python -I brain/ideas/2026-11-01_primordial-soup/structures.py

Reads ledger.jsonl, skill-library/lineage-ledger/LINEAGE.jsonl, every soup-born SKILL.md and
shared/organism.chain.jsonl. Prints the tables behind STRUCTURES_2026-11-05.md: organs (objects with many kept
skills), hub files (files most skills read), the food web's shape, name species, self-reference, parents,
the duplicate attractors, the keep-rate curve and the Swanson overlaps. Standard library only.
"""
import collections as C, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
PATH = re.compile(r"(?<![\w/])((?:shared|brain|tv-[a-z]+|data|plans|skill-library|receipts|mindpack|skills-archive|living_prompts|tools|\.claude|harness|nodules|blocks)/[\w./\-]+|[A-Z_]+\.md)")
REPORT_ONLY = re.compile(r"report only|edit nothing|change no file|changes nothing|never edit|leave .* unchanged|append nothing|do not edit|do not write", re.I)
WRITES = re.compile(r"\b(write|append|save|record)\b", re.I)


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()]


def main():
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    led = {r["name"]: r for r in jl(HERE / "ledger.jsonl") if "name" in r}
    soup = [r for r in jl(LIB / "lineage-ledger/LINEAGE.jsonl") if str(r.get("operator", "")).startswith("soup")]
    skills = []
    for r in soup:
        p = LIB / r["skill"] / "SKILL.md"
        if p.exists():
            L = led.get(r["skill"], {})
            skills.append(dict(name=r["skill"], parents=r.get("parents") or [], body=p.read_text(encoding="utf8", errors="replace"),
                               object=L.get("object"), reactor=L.get("reactor"), track=L.get("track"), fate=L.get("fate"), fas=L.get("fas"), use=L.get("use")))
    kept = [s for s in skills if s["fate"] != "dead"]
    names = {s["name"] for s in skills}
    cands = list(led.values())
    print(f"candidates in ledger {len(cands)}; fates {dict(C.Counter(r['fate'] for r in cands))}")
    print(f"soup-born skills on disk {len(skills)}; not dead {len(kept)}; with a shell command {sum(1 for s in kept if re.search(r'`(python|grep|git|wc|cut|sort|awk|find|ls|cat|sed)\b', s['body']))}")
    print(f"kept that say report-only or edit nothing: {sum(1 for s in kept if REPORT_ONLY.search(s['body']))}")
    print(f"status lines: {dict(C.Counter((re.search(r'Status: (.{0,40})', s['body']) or [None, 'none'])[1].split('(')[0].strip() for s in skills))}")
    print(f"ever run: {dict(C.Counter((re.search(r'Tested: ([^.]*)', s['body']) or [None, 'never'])[1][:45] for s in skills))}")

    print("\n## Organs: objects with 6 or more kept skills")
    obj = C.defaultdict(list)
    for s in kept:
        obj[s["object"] or "(round one, no object)"].append(s["name"])
    for o, v in sorted(obj.items(), key=lambda kv: -len(kv[1])):
        if len(v) >= 6:
            print(f"{len(v):3d}  {o}")

    print("\n## Hub files: read by the most kept skills (paths named in steps)")
    reads, files, writes = {}, C.Counter(), C.defaultdict(set)
    for s in skills:
        body = s["body"].split("Born from:")[0]
        ps = {p.rstrip(".") for p in PATH.findall(body)}
        reads[s["name"]] = ps
        files.update(ps)
        for line in body.splitlines():
            if WRITES.search(line):
                writes[s["name"]].update(p.rstrip(".") for p in PATH.findall(line))
    for f, c in files.most_common(25):
        print(f"{c:3d}  {f}")
    chains = [(a, x, b) for a, xs in writes.items() for x in xs for b, rs in reads.items() if b != a and x in rs]
    print(f"\nfood web: {len(files)} distinct files read; skills whose steps mention writing a path {len(writes)}; writer-to-reader pairs by text {len(chains)} (nearly all are false: the writing verb is in a sentence that forbids it)")

    print("\n## Species: last word of kept names")
    print(C.Counter(s["name"].split("-")[-1] for s in kept).most_common(20))
    print("## first word of kept names")
    print(C.Counter(s["name"].split("-")[0] for s in kept).most_common(20))
    print(f"prediction-form (prereg, predict, lock, before reading, wager): {sum(1 for s in kept if re.search(r'prereg|predict|forecast|lock|before reading|wager|bet', s['name'] + s['body'][:400], re.I))}")
    print(f"two-date form (lag, since, newer than, two versions): {sum(1 for s in kept if re.search(r'two dates|two versions|since|newer than|lag|age\b|between .* and', s['body'][:600], re.I))}")

    print("\n## Self-reference and parents")
    print(f"kept skills whose object is the soup's own folder: {sum(1 for s in kept if s['object'] and 'primordial-soup' in s['object'])}")
    print(f"skills naming a soup-born parent: {sum(1 for s in skills if any(p in names for p in s['parents']))} of {len(skills)} (parents are writer-declared)")
    print("most-cited parents:", C.Counter(p for s in skills for p in s["parents"]).most_common(12))

    print("\n## Attractors: existing skills that duplicate deaths were measured against")
    lib = {p.name for p in LIB.iterdir() if p.is_dir()}
    cited = C.Counter()
    for r in cands:
        if r["fate"] == "dead":
            for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+){1,}", r.get("why", "")):
                if w in lib:
                    cited[(w, "soup-born" if w in names else "older")] += 1
    print(cited.most_common(25))
    print(f"soup-born among cited attractors: {sum(v for (w, k), v in cited.items() if k == 'soup-born')} of {sum(cited.values())}")

    print("\n## Keep rate by 100 candidates, wave 1 (automated judges)")
    w1 = [r for r in cands if r["wave"] == 1]
    for i in range(0, len(w1), 100):
        seg = w1[i:i + 100]
        print(f"{i:4d}-{i + len(seg):4d}  {sum(r['fate'] == 'kept' for r in seg) / len(seg):.2f}  top reactors {C.Counter(r['reactor'] for r in seg).most_common(2)}")
    liv = [r for r in cands if r["wave"] == "living"]
    print(f"living wave: {len(liv)} decided, kept {sum(r['fate'] == 'kept' for r in liv)}")

    print("\n## Swanson overlaps: organism.chain's 'not in record' items against soup skill bodies")
    org = jl(ROOT / "shared/organism.chain.jsonl")
    if org:
        stop = {"needs", "record", "which", "their", "there", "would", "cannot", "installed", "because", "every", "before", "after"}
        for k, v in org[0]["body"].get("not_in_record", {}).items():
            terms = [w for w in re.findall(r"[a-z]{5,}", v.lower()) if w not in stop][:6]
            hits = [s["name"] for s in kept if sum(t in s["body"].lower() for t in terms) >= 3]
            print(f"{k}: {len(hits)} skills share 3+ of {terms}: {hits[:6]}")


if __name__ == "__main__":
    main()
