"""transform-fed-prompts: turn a fed document into competing, ranked candidates.

python fed_candidates.py DOC.md [--library SKILLS_ROOT] [--top 15] [--json]
python fed_candidates.py --selftest

1. split DOC into items: each bullet / numbered line / paragraph (5+ words), carrying its heading as context
2. near-duplicates (word-shingle Jaccard >= 0.5) collapse into the first one (merged count kept)
3. three scores per item:
   concreteness  numbers, file names, code identifiers, dates, quoted strings (per 10 words, capped)
   action        an imperative build/measure verb leads the item, or a 'so that / then' outcome is stated
   novelty       1 - max TF-IDF cosine against the descriptions of a skill library (every SKILL.md under
                 --library); without --library novelty is 1 and only within-document overlap counts
4. total = z(concreteness) + z(action) + z(novelty); ranked, with the closest existing skill named.
"""
import argparse, json, math, re, statistics, sys, tempfile
from pathlib import Path

WORD = re.compile(r"[a-z][a-z0-9_]+")
VERBS = {"build", "measure", "test", "compute", "compare", "find", "add", "write", "check", "rank", "score", "count",
         "detect", "plot", "track", "replace", "split", "merge", "estimate", "simulate", "verify", "turn", "make",
         "run", "log", "flag", "list", "fit", "prove", "refuse", "gate", "record", "map"}
STOP = set("the a an and or of to in on for with by is are be it this that as at from into each every any our we you".split())


def items(text):
    out, head, para = [], "", []

    def flush():
        if para:
            s = " ".join(para).strip()
            if len(s.split()) >= 5:
                out.append({"text": s, "heading": head})
            para.clear()

    for ln in text.replace("\r\n", "\n").split("\n"):
        s = ln.strip()
        if s.startswith("#"):
            flush()
            head = s.lstrip("#").strip()
        elif re.match(r"^([-*+]|\d+[.)])\s+", s):
            flush()
            para.append(re.sub(r"^([-*+]|\d+[.)])\s+", "", s))
            flush()
        elif not s:
            flush()
        else:
            para.append(s)
    flush()
    return out


def words(s):
    return [w for w in WORD.findall(s.lower()) if w not in STOP]


def shingles(s, k=3):
    w = words(s)
    return {tuple(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def concreteness(s):
    n = len(re.findall(r"\d+(\.\d+)?%?", s)) + len(re.findall(r"\b[\w-]+\.(py|md|json|jsonl|csv|txt|bat|ps1)\b", s))
    n += len(re.findall(r"\b[a-z]+_[a-z_]+\b|\b[a-z]+-[a-z-]+\b", s)) + len(re.findall(r"[\"'`][^\"'`]{2,}[\"'`]", s))
    return min(3.0, 10.0 * n / max(1, len(s.split())))


def action(s):
    w = words(s)
    lead = 1.0 if w and w[0] in VERBS else 0.0
    return lead + (0.5 if re.search(r"\bso that\b|\bthen\b|\bwhich (gives|tells|says)\b", s.lower()) else 0.0) + 0.1 * sum(x in VERBS for x in w)


def library_docs(root):
    docs = []
    for p in sorted(Path(root).glob("*/SKILL.md")):
        t = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^description:\s*(.*)$", t, re.M)
        docs.append((p.parent.name, p.parent.name.replace("-", " ") + " " + (m.group(1) if m else t[:600])))
    return docs


def tfidf(docs_words):
    df = {}
    for ws in docs_words:
        for w in set(ws):
            df[w] = df.get(w, 0) + 1
    N = len(docs_words)
    vecs = []
    for ws in docs_words:
        tf = {}
        for w in ws:
            tf[w] = tf.get(w, 0) + 1
        v = {w: c * math.log((N + 1) / (df[w] + 0.5)) for w, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({w: x / norm for w, x in v.items()})
    return vecs


def cos(a, b):
    return sum(x * b.get(w, 0.0) for w, x in a.items())


def rank(text, library=None):
    its = items(text)
    kept = []
    for it in its:
        sh = shingles(it["text"])
        for k in kept:
            if len(sh & k["sh"]) / max(1, len(sh | k["sh"])) >= 0.5:
                k["merged"] += 1
                break
        else:
            kept.append({**it, "sh": sh, "merged": 0})
    lib = library_docs(library) if library else []
    vecs = tfidf([words(k["text"]) for k in kept] + [words(d) for _, d in lib])
    for i, k in enumerate(kept):
        sims = [(cos(vecs[i], vecs[len(kept) + j]), lib[j][0]) for j in range(len(lib))]
        best = max(sims) if sims else (0.0, None)
        k.update(concreteness=round(concreteness(k["text"]), 3), action=round(action(k["text"]), 3),
                 novelty=round(1 - best[0], 3), closest=best[1])
    for key in ("concreteness", "action", "novelty"):
        xs = [k[key] for k in kept]
        m, sd = (statistics.mean(xs), statistics.pstdev(xs)) if xs else (0, 0)
        for k in kept:
            k["z_" + key] = (k[key] - m) / sd if sd else 0.0
    for k in kept:
        k["total"] = round(k["z_concreteness"] + k["z_action"] + k["z_novelty"], 3)
        del k["sh"]
    return sorted(kept, key=lambda k: -k["total"])


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    doc = ("# Ideas\n- Measure the fill rate of forward_ledger.jsonl at 3 horizons so that we know 80% are scored\n"
           "- It would be nice to think about markets in general and many other things somehow\n"
           "- Compute a rolling bootstrap confidence interval for the sharpe ratio of returns\n"
           "- compute a rolling bootstrap confidence interval for the sharpe ratio of daily returns\n"
           "short one\n")
    with tempfile.TemporaryDirectory() as td:
        lib = Path(td)
        (lib / "bootstrap-ci").mkdir()
        (lib / "bootstrap-ci" / "SKILL.md").write_text("---\nname: bootstrap-ci\ndescription: bootstrap confidence interval for the sharpe ratio of returns\n---\n", encoding="utf-8")
        r = rank(doc, lib)
        ck("items split, short line dropped", len(items(doc)) == 4)
        ck("near-duplicate collapsed (merged 1)", len(r) == 3 and any(k["merged"] == 1 for k in r))
        ck("concrete actionable novel item ranks first", "fill rate" in r[0]["text"])
        ck("library duplicate ranks last, below even the vague item", "bootstrap" in r[-1]["text"])
        ck("without a library the vague item ranks last", "nice to think" in rank(doc)[-1]["text"])
        boot = next(k for k in r if "bootstrap" in k["text"])
        ck("item matching a library skill has low novelty and names it", boot["novelty"] < 0.5 and boot["closest"] == "bootstrap-ci")
        ck("heading carried as context", r[0]["heading"] == "Ideas")
    ck("no library -> novelty 1", all(k["novelty"] == 1 for k in rank(doc)))
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("doc", nargs="?")
    ap.add_argument("--library")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.doc:
        ap.error("DOC is required")
    r = rank(Path(a.doc).read_text(encoding="utf-8", errors="replace"), a.library)
    if a.json:
        print(json.dumps(r[:a.top], indent=1))
        return 0
    print(f"{len(r)} candidates (after merging near-duplicates)")
    for i, k in enumerate(r[:a.top], 1):
        print(f"{i:>3}. {k['total']:+.2f} C{k['concreteness']:.1f} A{k['action']:.1f} N{k['novelty']:.2f}"
              f"{' x' + str(k['merged'] + 1) if k['merged'] else ''}  {k['text'][:110]}"
              + (f"   [closest: {k['closest']}]" if k["closest"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
