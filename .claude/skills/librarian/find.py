"""Find a custom skill in skill-library/ by the words of a task, without installing it.

Usage: find.py WORDS...          best matches (top 8), ours AND found
       find.py -n 20 WORDS...    more matches
       find.py --ours WORDS...   only ours (skill-library/)
       find.py --name NAME       one skill by exact name
       find.py --selftest
Ranks by a blend of word overlap and BM25 over name and description, from an index cached in the temp folder.
Found skills (skills-extras/found/catalogue.tsv: skills from the internet, vetted, never installed) are marked
[found]; their path is a local copy of the SKILL.md when one was made, else github:<repo>@<commit>/<path>.
In GithubMaster its own catalogue (loadout/skills/, which no session lists) is searched too, marked [ghm]: such a
skill is installed with loadout/skillsGHM.py, which fills in its {{GHM}} paths.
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
GHM = _HERE.parents[3]
GHM_SKILLS = GHM / "loadout" / "skills"          # absent where this file was copied into another repo
ALONE = LIB is None and GHM_SKILLS.is_dir()      # no big library (it is the owner's brain repo): GithubMaster's own skills answer
if ALONE:
    LIB = _HERE.parents[1]
if LIB is None and sys.argv[1:] != ["--selftest"]:
    sys.exit("find.py: no skill-library found; set SKILL_LIBRARY. Looked in: " + ", ".join(str(p) for p in CANDIDATES if p))
FOUND = LIB.parent / "skills-extras" / "found" if LIB else None
CACHE = Path(tempfile.gettempdir()) / ("skill_finder_index_v5ghm.json" if GHM_SKILLS.is_dir() else "skill_finder_index_v4.json")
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
    paths = list(LIB.glob("*/SKILL.md"))
    cat = FOUND / "catalogue.tsv"
    ghm = sorted(GHM_SKILLS.glob("*/*/*.*/SKILL.md"))
    stamp = [len(paths) + len(ghm), max((p.stat().st_mtime for p in paths + ghm), default=0), LIB.as_posix(),
             cat.stat().st_mtime if cat.is_file() else 0]
    try:
        cached = json.loads(CACHE.read_text(encoding="utf-8"))
        if cached["stamp"] == stamp:
            return cached["docs"]
    except (OSError, ValueError, KeyError):
        pass
    docs = []
    catalogued = set(ghm)
    for p in paths + ghm:
        with p.open(encoding="utf-8", errors="replace") as f:
            raw = f.read(4000)
        name, desc = head(raw, p.parent.name)
        body = stems(re.sub(r"^---.*?---", "", raw, flags=re.S))
        docs.append(dict(name=name, desc=desc, path=p.as_posix(), name_st=stems(name.replace("-", " ")), desc_st=stems(desc), body_st=body))
        if p in catalogued:
            docs[-1]["ghm"] = 1
    ours = {d["name"] for d in docs if not d.get("ghm")}          # the library's own wins a shared name
    docs = [d for d in docs if not (d.get("ghm") and d["name"] in ours)]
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
    held = [want.intersection(d.get("body_st", [])) for d in docs]     # only the query's words are ever counted
    df = Counter(s for words in held for s in words)
    avg = sum(len(d.get("body_st", [])) for d in docs) / max(len(docs), 1)
    hits = []
    for d, words in zip(docs, held):
        b = d.get("body_st", [])
        tf = {w: b.count(w) for w in words}
        score = sum(math.log(1 + (len(docs) - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * (K1 + 1) / (tf[w] + K1 * (1 - B + B * len(b) / max(avg, 1))) for w in tf)
        if score:
            hits.append((round(score, 1), d))
    hits.sort(key=lambda h: (-h[0], h[1]["name"]))
    return hits


def rank_bm25(query, docs):
    want = set(stems(query))
    held = [want.intersection(d["name_st"]) | want.intersection(d["desc_st"]) for d in docs]
    df = Counter(s for words in held for s in words)
    lengths = [len(d["desc_st"]) + NAME_WEIGHT * len(d["name_st"]) for d in docs]
    avg = sum(lengths) / max(len(lengths), 1)
    hits = []
    for d, n, words in zip(docs, lengths, held):
        if not words:
            continue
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


def selftest():
    import subprocess
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp) / "skill-library" / "kettle-whistle"
        lib.mkdir(parents=True)
        (lib / "SKILL.md").write_text("---\nname: kettle-whistle\ndescription: tune the whistle of a kettle\n---\nBoil water.\n", encoding="utf-8")
        env = {**os.environ, "SKILL_LIBRARY": str(lib.parent), "TMPDIR": tmp, "TEMP": tmp, "TMP": tmp}

        def run(*words):
            done = subprocess.run([sys.executable, "-B", str(_HERE), *words], capture_output=True, text=True, env=env)
            return done.stdout + done.stderr
        bad += ["the library's skill is not found"] * ("kettle-whistle" not in run("kettle", "whistle"))
        if GHM_SKILLS.is_dir():
            ask = ("deny", "rules", "bypass", "wrapper")
            bad += ["GithubMaster's catalogue is not searched"] * ("[ghm] deny-bypass-audit" not in run(*ask))
            bad += ["--name does not say how to install a catalogue skill"] * ("install <repo> deny-bypass-audit-rules" not in run("--name", "deny-bypass-audit-rules"))
            bad += ["--ours lists a catalogue skill"] * ("[ghm]" in run("--ours", *ask))
    print("\n".join(bad) or "find.py selftest OK")
    return 1 if bad else 0


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    top = 8
    if argv[:1] == ["-n"]:
        top, argv = int(argv[1]), argv[2:]
    ours_only = argv[:1] == ["--ours"]
    if ours_only:
        argv = argv[1:]
    if argv[:1] == ["--name"]:
        path = LIB / argv[1] / "SKILL.md"
        if not path.is_file():
            hit = [d for d in load_index() if d.get("found") and d["name"] == argv[1]]
            if hit:
                print(f"[found] Read {hit[0]['path']} (a found skill: reverse engineer it, do not install it)")
                return 0
            for d in load_index():
                if d.get("ghm") and d["name"] == argv[1]:
                    print(f"[ghm] {d['path']} (GithubMaster's catalogue; install: python {(GHM / 'loadout' / 'skillsGHM.py').as_posix()} "
                          f"install <repo> {argv[1]})")
                    return 0
        print(f"Read and follow {path.as_posix()}" if path.is_file() else f"NO SKILL named {argv[1]}")
        return 0 if path.is_file() else 1
    query = " ".join(argv)
    if not stems(query):
        print(__doc__)
        return 2
    docs = load_index()
    hits = rank(query, [d for d in docs if not d.get("found") and (ALONE or not d.get("ghm"))] if ours_only else docs)
    for score, d in hits[:top]:
        tag = "[found] " if d.get("found") else "[ghm] " if d.get("ghm") else ""
        print(f"{score:5}  {tag}{d['name']}  {d['path']}  - {d['desc'][:160]}")
    if not hits:
        print("NO MATCH. Try other words.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
