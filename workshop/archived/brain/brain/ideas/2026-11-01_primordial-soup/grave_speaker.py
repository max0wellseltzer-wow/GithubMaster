"""The dead judge the living. Every skill the soup killed left a reason; a living skill or a pending candidate whose
description is nearest to a dead one hears that reason before anyone judges it again. No model is called.

  python grave_speaker.py speak [K]        the K living skills (kept in the ledger) closest to a death, with the death's reason
  python grave_speaker.py ask NAME         one skill or pending candidate: its nearest three deaths and their reasons
  python grave_speaker.py pending          every candidate in pending.jsonl, each with its nearest death; WARNED if above the line
  python grave_speaker.py --selftest

The grave: the 15 skills in brain/_archive/2026-11-02_soup-killed (Max's own kills) and every ledger row with fate dead
(483, each with a why). Nearness is TF-IDF cosine over description words, stdlib only. The line is LINE: above it the
candidate inherits the death's reason as a warning it must answer in its own text; it never inherits the verdict itself,
because a human or a living judge still decides. An empty result means no living skill resembles a dead one that closely.
"""
import collections as C, json, math, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB, GRAVE = ROOT / "skill-library", ROOT / "brain/_archive/2026-11-02_soup-killed"
LEDGER, VERD, PENDING = HERE / "ledger.jsonl", HERE / "living_verdicts.jsonl", HERE / "pending.jsonl"
LINE = 0.45
STOP = set("the a an of to in for and or is it its this that whenever use with on by from as at be are was were not no one each every when which what".split())


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def words(text):
    return [w for w in re.findall(r"[a-z][a-z0-9_]+", text.lower()) if w not in STOP and len(w) > 2]


def desc_of(name):
    for base in (LIB, GRAVE):
        p = base / name / "SKILL.md"
        if p.is_file():
            t = p.read_text(encoding="utf8", errors="replace")
            return next((x[13:] for x in t.splitlines() if x.startswith("description: ")), "")
    return ""


def the_dead():
    """name -> (description, reason). Max's grave first, then every dead ledger row; a name appears once."""
    dead = {}
    last = {}
    for v in jl(VERD):
        if not v.get("overrule"):          # the judge's reason speaks; Max's agreement is recorded beside it, not instead of it
            last[v["id"]] = v
    for d in sorted(GRAVE.iterdir()) if GRAVE.exists() else []:
        if (d / "SKILL.md").is_file():
            v = last.get(d.name, {})
            dead[d.name] = (desc_of(d.name), v.get("why", "killed; reason not recorded") + " [Max agreed]", "grave")
    for r in jl(LEDGER):
        if r.get("fate") == "dead" and r["name"] not in dead and r.get("d"):
            dead[r["name"]] = (r["d"], r.get("why", ""), r.get("judge", "auto"))
    return dead


def the_living():
    seen, out = set(), {}
    for r in jl(LEDGER):
        if r.get("fate") == "kept" and r["name"] not in seen and r.get("d"):
            seen.add(r["name"]); out[r["name"]] = r["d"]
    return out


def tfidf(docs):
    """docs: name -> text. Returns name -> {word: weight}, unit length."""
    toks = {n: words(t) for n, t in docs.items()}
    df = C.Counter(w for ws in toks.values() for w in set(ws))
    N = len(docs)
    vec = {}
    for n, ws in toks.items():
        tf = C.Counter(ws)
        v = {w: (1 + math.log(c)) * math.log((N + 1) / (df[w] + 1)) for w, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vec[n] = {w: x / norm for w, x in v.items()}
    return vec


def cosine(a, b):
    return sum(x * b.get(w, 0.0) for w, x in a.items()) if len(a) < len(b) else sum(x * a.get(w, 0.0) for w, x in b.items())


def nearest(living, dead, k=3):
    """pure core: (name -> desc) living, (name -> (desc, why, judge)) dead -> name -> [(score, dead_name, why, judge)]"""
    vec = tfidf({**{"L:" + n: d for n, d in living.items()}, **{"D:" + n: d for n, (d, _, _) in dead.items()}})
    dv = {n: vec["D:" + n] for n in dead}
    out = {}
    for n in living:
        lv = vec["L:" + n]
        scored = sorted(((cosine(lv, v), m) for m, v in dv.items() if m != n), reverse=True)[:k]
        out[n] = [(round(s, 3), m, dead[m][1], dead[m][2]) for s, m in scored]
    return out


def speak(k):
    near = nearest(the_living(), the_dead(), 1)
    rows = sorted(((v[0][0], n, v[0]) for n, v in near.items() if v), reverse=True)[:k]
    for s, n, (score, m, why, judge) in rows:
        print(f"{'WARNED' if s >= LINE else '      '} {s:.2f}  {n:<40} nearest death {m} ({judge}): {why[:90]}")
    warned = sum(1 for s, *_ in rows if s >= LINE)
    print(f"{len(near)} living skills, {len(the_dead())} dead; {warned} of the top {len(rows)} above the line {LINE}")


def ask(name):
    d = desc_of(name) or next((c["d"] for c in jl(PENDING) if c["name"] == name), "")
    if not d:
        raise SystemExit(f"{name}: no description in the library, the grave or pending.jsonl")
    for s, m, why, judge in nearest({name: d}, the_dead(), 3)[name]:
        print(f"{'WARNED' if s >= LINE else '      '} {s:.2f}  {m} ({judge}): {why[:120]}")


def pending():
    cands = {c["name"]: c["d"] for c in jl(PENDING)}
    if not cands:
        print("pending.jsonl is empty: nothing waits to be judged"); return
    for n, v in nearest(cands, the_dead(), 1).items():
        s, m, why, judge = v[0]
        print(f"{'WARNED' if s >= LINE else '      '} {s:.2f}  {n:<34} nearest death {m} ({judge}): {why[:80]}")


def selftest():
    living = {"a": "counts duplicate keys in the actions file before dividends are summed", "b": "renders the commit history as a folk tune in abc notation"}
    dead = {"x": ("finds duplicate symbol kind date keys in the actions file before dividends or splits are summed", "duplicate of a kept scan", "auto"),
            "y": ("draws a daily lot from brain files", "not useful enough", "living")}
    near = nearest(living, dead, 2)
    assert near["a"][0][1] == "x" and near["a"][0][0] >= LINE, near["a"]
    assert near["b"][0][0] < LINE, near["b"]
    assert near["a"][0][2] == "duplicate of a kept scan", "the reason must travel with the match"
    assert nearest({"a": "anything"}, {"a": ("anything", "self", "auto")}, 1)["a"] == [], "a skill is never its own death"
    print("PASS grave_speaker selftest: planted bugs caught: nearest not nearest, reason dropped, unrelated above the line, self-match")


if __name__ == "__main__":
    a = sys.argv[1:] or ["speak"]
    if a[0] == "speak":
        speak(int(a[1]) if len(a) > 1 else 25)
    elif a[0] == "ask":
        ask(a[1])
    elif a[0] == "pending":
        pending()
    elif a[0] == "--selftest":
        selftest()
    else:
        print(__doc__)
