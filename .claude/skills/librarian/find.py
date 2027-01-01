"""Find a custom skill in skill-library/ by the words of a task, without installing it.

Usage: find.py WORDS...          best matches (top 8), ours AND found
       find.py -n 20 WORDS...    more matches
       find.py --ours WORDS...   only ours (skill-library/)
       find.py --name NAME       one skill by exact name
Ranks by a blend of word overlap and BM25 over name and description, from an index cached in the temp folder.
Found skills (skills-extras/found/catalogue.tsv: skills from the internet, vetted, never installed) are marked
[found]; their path is a local copy of the SKILL.md when one was made, else github:<repo>@<commit>/<path>.
"""
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve()
CANDIDATES = [os.environ.get("SKILL_LIBRARY", ""), _HERE.parents[3] / "skill-library",
              _HERE.parents[4] / "brain" / "skill-library",  # cloud: <repo>/.claude/skills/librarian/, brain cloned beside the repo (2026-11-28)
              _HERE.parents[1] if _HERE.parents[1].name == "skill-library" else "",  # this copy lives in skill-library/librarian/ (brain repo, 2026-11-16)
              "C:/Autotrade/skill-library"]
LIB = next((Path(p) for p in CANDIDATES if p and Path(p).is_dir()), None)
# No library here (it is the owner's brain repo): search the skills GithubMaster itself holds.
OWN = [] if LIB else [folder for folder in (_HERE.parents[3] / "loadout", _HERE.parents[1]) if folder.is_dir()]
if LIB is None and OWN:
    LIB = _HERE.parents[1]
if LIB is None:
    sys.exit("find.py: no skill-library found; set SKILL_LIBRARY. Looked in: " + ", ".join(str(p) for p in CANDIDATES if p))
FOUND = LIB.parent / "skills-extras" / "found"
CACHE = Path(tempfile.gettempdir()) / "skill_finder_index_v4.json"
K1, B, NAME_WEIGHT = 1.2, 0.75, 3


def head(text, fallback):
    """Return (name, description) from a SKILL.md's frontmatter."""
    name = re.search(r"^name:\s*(.+)$", text, re.M)
    desc = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|^---)", text, re.M | re.S)
    return (name.group(1).strip() if name else fallback,
            " ".join(desc.group(1).split()).strip("\"'") if desc else "")


def stems(text):
    return [w[:5] for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2]


def load_index():
    """One entry per skill. Rebuilt only when a SKILL.md's time stamp or the skill count changes."""
    paths = [p for folder in OWN for p in folder.rglob("SKILL.md")] if OWN else list(LIB.glob("*/SKILL.md"))
    cat = FOUND / "catalogue.tsv"
    stamp = [len(paths), max((p.stat().st_mtime for p in paths), default=0), LIB.as_posix(),
             cat.stat().st_mtime if cat.is_file() else 0]
    try:
        cached = json.loads(CACHE.read_text(encoding="utf-8"))
        if cached["stamp"] == stamp:
            return cached["docs"]
    except (OSError, ValueError, KeyError):
        pass
    docs = []
    for p in paths:
        with p.open(encoding="utf-8", errors="replace") as f:
            raw = f.read(4000)
        name, desc = head(raw, p.parent.name)
        body = stems(re.sub(r"^---.*?---", "", raw, flags=re.S))
        docs.append(dict(name=name, desc=desc, path=p.as_posix(), name_st=stems(name.replace("-", " ")), desc_st=stems(desc), body_st=body))
    docs += load_found(cat, {d["name"] for d in docs})
    try:
        tmp = CACHE.with_suffix(f".{os.getpid()}")
        tmp.write_text(json.dumps(dict(stamp=stamp, docs=docs)), encoding="utf-8")
        tmp.replace(CACHE)
    except OSError:
        pass
    return docs


def load_found(cat, ours):
    """Found skills from the catalogue: name and description only (no body), so they rank on what they claim."""
    if not cat.is_file():
        return []
    import csv
    csv.field_size_limit(1 << 20)
    out = []
    with cat.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["name"] in ours:
                continue
            repo = r["source"].split("@")[0].replace("/", "__", 1)
            copy = FOUND / "copies" / repo / r["path"] / "SKILL.md"
            path = copy.as_posix() if r["copy"] == "yes" else f"github:{r['source']}/{r['path']}/SKILL.md"
            out.append(dict(name=r["name"], desc=r["description"], path=path, found=1,
                            name_st=stems(r["name"].replace("-", " ")), desc_st=stems(r["description"]), body_st=[]))
    return out


def rank_overlap(query, docs):
    want = set(stems(query))
    hits = [(3 * len(want & set(d["name_st"])) + len(want & set(d["desc_st"])), d) for d in docs]
    return sorted([h for h in hits if h[0]], key=lambda h: (-h[0], h[1]["name"]))


def rank(query, docs):
    """Blend word overlap, BM25 and a skill-body BM25 by rank. Top-8 on 45 real pairs with 1,959 skills: 19 against 17 without bodies
    (seen pairs, so provisional). A usage-weighted variant was rejected: it only pushed skill-maestro up (brain/library/skill-finder-exam)."""
    scores, by_name = Counter(), {}
    for ranked in (rank_overlap(query, docs), rank_bm25(query, docs), rank_body(query, docs)):
        for r, (_, d) in enumerate(ranked, 1):
            scores[d["name"]] += 1 / (60 + r)
            by_name[d["name"]] = d
    return [(round(1000 * s, 1), by_name[n]) for n, s in sorted(scores.items(), key=lambda x: (-x[1], x[0]))]


def rank_body(query, docs):
    want = set(stems(query))
    df = Counter(s for d in docs for s in set(d.get("body_st", [])) if s in want)
    avg = sum(len(d.get("body_st", [])) for d in docs) / max(len(docs), 1)
    hits = []
    for d in docs:
        b = d.get("body_st", [])
        tf = Counter(s for s in b if s in want)
        score = sum(math.log(1 + (len(docs) - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * (K1 + 1) / (tf[w] + K1 * (1 - B + B * len(b) / max(avg, 1))) for w in tf)
        if score:
            hits.append((round(score, 1), d))
    hits.sort(key=lambda h: (-h[0], h[1]["name"]))
    return hits


def rank_bm25(query, docs):
    want = set(stems(query))
    df = Counter(s for d in docs for s in set(d["name_st"]) | set(d["desc_st"]))
    lengths = [len(d["desc_st"]) + NAME_WEIGHT * len(d["name_st"]) for d in docs]
    avg = sum(lengths) / max(len(lengths), 1)
    hits = []
    for d, n in zip(docs, lengths):
        tf = Counter(d["desc_st"])
        for s in d["name_st"]:
            tf[s] += NAME_WEIGHT
        score = 0.0
        for w in want:
            if tf[w]:
                idf = math.log(1 + (len(docs) - df[w] + 0.5) / (df[w] + 0.5))
                score += idf * tf[w] * (K1 + 1) / (tf[w] + K1 * (1 - B + B * n / max(avg, 1)))
        if score:
            hits.append((round(score, 1), d))
    hits.sort(key=lambda h: (-h[0], h[1]["name"]))
    return hits


def main(argv):
    top = 8
    if argv[:1] == ["-n"]:
        top, argv = int(argv[1]), argv[2:]
    ours_only = argv[:1] == ["--ours"]
    if ours_only:
        argv = argv[1:]
    if argv[:1] == ["--name"]:
        path = LIB / argv[1] / "SKILL.md"
        if not path.is_file():
            hit = [d for d in load_index() if (d.get("found") or OWN) and d["name"] == argv[1]]
            if hit and OWN:
                print(f"Read and follow {hit[0]['path']}")
                return 0
            if hit:
                print(f"[found] Read {hit[0]['path']} (a found skill: reverse engineer it, do not install it)")
                return 0
        print(f"Read and follow {path.as_posix()}" if path.is_file() else f"NO SKILL named {argv[1]}")
        return 0 if path.is_file() else 1
    query = " ".join(argv)
    if not stems(query):
        print(__doc__)
        return 2
    docs = load_index()
    hits = rank(query, [d for d in docs if not d.get("found")] if ours_only else docs)
    for score, d in hits[:top]:
        tag = "[found] " if d.get("found") else ""
        print(f"{score:5}  {tag}{d['name']}  {d['path']}  - {d['desc'][:160]}")
    if not hits:
        print("NO MATCH. Try other words.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
