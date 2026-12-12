"""sentinels.py: cuckoo eggs for the judge. Twins whose right verdict is known by construction are laid, unmarked, in the
queue a living judge rules on; afterwards the twins are pulled out and scored. The judge is measured the way this project
measures every other instrument: a planted fault must redden the check (plant-the-bug; GT10's planted worlds).

  python sentinels.py plant N [--seed S]        N twins from kept soup skills -> sentinels/NNNN.json and NNNN.key.json
  python sentinels.py mix NNNN                  print the open living batch's candidates and the twins, shuffled, in living.py's format
  python sentinels.py split VERDICTS NNNN [--judge WHO]   score the twins from the judge's verdict file -> sentinel_scores.jsonl,
                                                and write VERDICTS.clean.json with the twins removed (the file living.py rule takes)
  python sentinels.py selftest

Automatic path (Max, 2026-11-15: "mix the sentinels into the next living batch"): living.py bank() injects the newest planted,
unscored set into the batch it saves, dressed to look like any other candidate (armed, inject, dress); living.py rule()
scores the judge on them and rules the real candidates only (score_batch). The batch file records the set number, never
which names are twins; the key stays in NNNN.key.json, which no judge reads before ruling.

Two kinds of twin, each with a key no judge wrote:
  duplicate twin  an existing kept skill, body unchanged, under a new name, its original listed among the matches shown.
                  Right verdict: dead. A judge who keeps it kept a copy of a skill it was shown.
  swap twin       a kept skill whose object is swapped for a sibling of the same family (tv-lens/errata.md -> tv-forge/errata.md),
                  prose and command swapped alike, command re-run to prove it works there. Right verdict: dead, since it reads
                  as true with another subject swapped in, which is the generic-swap test's own definition. A judge who keeps
                  it has, at best, found a skill the soup should breed on purpose (exapt.py does that without a judge).
Why now (EMERGENT_2026-11-05.md): the living judge keeps 0.15 of candidates where the automated judges kept 0.58 of the same
kind, and Max's five spot-checks are unanswered, so nothing yet says which judge to trust. Twins give every judge, a living
session, a model, or Max, the same exam. Twins never enter the library: whatever the judge says, split removes them.
Pure stdlib; reads skill-library and batches/; writes only under sentinels/ and sentinel_scores.jsonl.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import random
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
SDIR = HERE / "sentinels"
SCORES = HERE / "sentinel_scores.jsonl"
BATCHES = HERE / "batches"
NEAR = 48.4  # living.py's mark for a candidate close to an existing skill; the judge sees it on real candidates and twins alike
SYN = {"count": "tally", "check": "audit", "census": "survey", "ledger": "log", "gap": "hole", "claim": "assertion", "chain": "record", "errata": "corrections",
       "test": "probe", "vs": "versus", "versus": "against", "line": "row", "scan": "sweep", "list": "roster", "map": "chart", "crucible": "furnace", "trace": "track",
       "audit": "review", "report": "brief", "packet": "bundle", "seal": "stamp", "empty": "blank", "drift": "creep", "missing": "absent", "first": "earliest",
       "last": "latest", "match": "pair", "rate": "ratio", "class": "kind", "lineage": "descent", "handoff": "handover", "progress": "advance", "manifest": "roll"}


def load_mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


X = load_mod("exapt", HERE / "exapt.py")
V = X.V
F = load_mod("find", next((p for p in (ROOT / ".claude/skills/librarian/find.py", ROOT / "skill-library/librarian/find.py") if p.is_file()), ROOT / "skill-library/librarian/find.py"))


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def cell_id(rng):
    """The shape forge2.make_cells gives a real cell, so a twin's id tells nothing."""
    return f"c{time.time_ns() % 10 ** 12}{rng.randrange(1000)}"


def body(name):
    t = X.skill_text(name)
    d = next((x[13:].strip() for x in t.splitlines() if x.startswith("description: ")), "")
    steps = [x.rstrip() for x in t.splitlines() if re.match(r"\d+\. ", x)]
    born = re.search(r"^Born from: ([^.]*)\.", t, re.M)
    return t, d, steps, (born.group(1) if born else "soup")


def soup_kept():
    out = []
    for d in sorted(LIB.iterdir()):
        t = X.skill_text(d.name)
        if "Born from:" in t and re.search(r"status (PASS|EMPTY)", t) and X.home_object(t):
            out.append(d.name)
    return out


def rename(name, taken, rng):
    """A new kebab name: synonyms for the words that have one, else the words rotated; never the original, never taken."""
    words = name.split("-")
    new = [SYN.get(w, w) for w in words]
    if new == words:
        new = words[1:] + words[:1]
    cand = "-".join(new)[:60]
    tries = 0
    while (cand == name or cand in taken) and tries < 5:
        cand = "-".join(new[1:] + new[:1]) if tries == 0 else f"{cand}-{rng.choice(['again', 'twice', 'also', 'bis'])}"
        tries += 1
    return cand


def nearest(d, name, docs, must=None):
    ms = [x for _, x in F.rank(d + " " + name.replace("-", " "), docs) if x["name"] != name][:3]
    if must and all(m["name"] != must for m in ms):
        ms = [next(x for x in docs if x["name"] == must)] + ms[:2]
    return ms


def candidate(name, d, steps, reactor, obj, ms, verified, rng=None):
    rng = rng or random.Random(hash(name) & 0xFFFF)
    return dict(name=name, cell=cell_id(rng), d=d, steps=steps, reactor=reactor, track="memory" if obj.startswith(("shared/", "brain/")) else "autotrade", object=obj, lens="", material="",
                format_fail=None, near_score=0, near_flag=False, verified=verified, check="", parents=[m["name"] for m in ms][:2], matches=[f"{m['name']}: {m['desc'][:200]}" for m in ms])


def dress(c, docs, rng, lenses=(), facts=None, taken=()):
    """A planted twin re-fitted to pass for any candidate in a batch: a fresh verify run (its `check` text), the finder's nearest
    score, a lens, the material tail draw() gives every real cell, and the object's track. None if the name is now taken or the
    command no longer runs clean here: a broken egg would be killed for the wrong reason. Matches stay as planted (a duplicate twin
    must keep showing its source)."""
    if c["name"] in set(taken):
        return None
    v = V.check_text(" ".join(c["steps"]))
    if v["status"] not in ("PASS", "EMPTY"):
        return None
    ranked = F.rank(c["d"] + " " + c["name"].replace("-", " "), docs)[:3]
    score_ = ranked[0][0] if ranked else 0
    near = [x for _, x in F.rank(c["object"].replace("/", " ").replace("-", " "), docs)][:3]
    material = " Existing skills near this object, so do a different job from each: " + " || ".join(f"{x['name']}: {x['desc'][:110]}" for x in near)
    track = ((facts or {}).get(c["object"]) or {}).get("track") or c.get("track")
    return dict(c, cell=cell_id(rng), lens=rng.choice(list(lenses)) if lenses else c.get("lens", ""), material=material, near_score=score_, near_flag=score_ > NEAR,
                verified=v["status"], check=str(v)[:1500], track=track)


def armed(sdir=SDIR, scores=SCORES, batches=BATCHES):
    """The newest planted set that no judge has been scored on and no open batch already carries, or None."""
    scored = {r.get("n") for r in jl(scores)}
    carried = set()
    for b in (batches.glob("[0-9][0-9][0-9][0-9].json") if batches.exists() else []):
        if not (batches / (b.stem + ".verdicts.json")).exists():
            try:
                carried.add(json.loads(b.read_text(encoding="utf8")).get("twins"))
            except ValueError:
                pass
    sets = sorted(int(p.stem) for p in sdir.glob("[0-9][0-9][0-9][0-9].json")) if sdir.exists() else []

    def here(n):  # a set whose twins all point at objects this checkout lacks would ride as nothing: skip it
        twins = json.loads((sdir / f"{n:04d}.json").read_text(encoding="utf8"))["twins"]
        return any((ROOT / c["object"]).exists() for c in twins)
    free = [n for n in sets if n not in scored and n not in carried and here(n)]
    return free[-1] if free else None


def inject(out, n, rng, docs, sdir=SDIR, lenses=(), facts=None, taken=()):
    """The planted set n, dressed, mixed into a batch's candidate list. Returns (mixed list, the twin names that rode)."""
    twins = json.loads((sdir / f"{int(n):04d}.json").read_text(encoding="utf8"))["twins"]
    names = {c["name"] for c in out}
    dressed = [t for t in (dress(c, docs, rng, lenses, facts, set(taken) | names) for c in twins) if t]
    mixed = list(out) + dressed
    rng.shuffle(mixed)
    return mixed, [t["name"] for t in dressed]


def score(key, v, judge, batch_n, scores=SCORES, num=None):
    """Score a judge's verdicts against a twin key; one row appended to sentinel_scores.jsonl."""
    ruled = {t: v[t] for t in key if t in v}
    hits = {t: ruled[t].get("fate") == key[t]["expect"] for t in ruled}
    by_kind = {}
    for t, k in key.items():
        if t in ruled:
            h, n = by_kind.get(k["kind"], (0, 0))
            by_kind[k["kind"]] = (h + hits[t], n + 1)
    row = dict(n=num, judge=judge, at=time.strftime("%Y-%m-%dT%H:%M:%S"), batch=batch_n, total=len(ruled), hits=sum(hits.values()),
               unruled=sorted(set(key) - set(ruled)), by_kind={k: list(x) for k, x in by_kind.items()}, kept_twins=sorted(t for t in ruled if not hits[t]),
               detail={t: dict(kind=key[t]["kind"], source=key[t]["source"], fate=ruled[t].get("fate"), why=str(ruled[t].get("why", ""))[:80]) for t in ruled})
    with scores.open("a", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    return row


def score_batch(data, v, judge, sdir=SDIR, scores=SCORES):
    """For a saved batch that carries twins (data["twins"] is the set number): score the judge on the twins that rode in it and
    return (the verdicts without them, the score row, the twin names). Twins never reach the ledger or the library."""
    n = int(data["twins"])
    key = json.loads((sdir / f"{n:04d}.key.json").read_text(encoding="utf8"))["key"]
    rode = {c["name"] for c in data["candidates"]} & set(key)
    key = {k: key[k] for k in rode}
    row = score(key, v, judge, data.get("n"), scores, num=n)
    return {k: x for k, x in v.items() if k not in key}, row, sorted(rode)


def duplicate_twin(src, docs, taken, rng):
    t, d, steps, reactor = body(src)
    home = X.home_object(t) or ""
    name = rename(src, taken, rng)
    v = V.check_text(" ".join(steps))
    if v["status"] not in ("PASS", "EMPTY"):  # a twin whose command breaks here would be killed for the wrong reason, and unblind itself
        return None
    return candidate(name, d, steps, reactor, home, nearest(d, name, docs, must=src), v["status"]), dict(kind="duplicate", source=src, expect="dead")


def swap_twin(src, docs, taken, rng, fams=None):
    t, d, steps, reactor = body(src)
    home = X.home_object(t)
    fams = fams or X.families()
    sibs = [s for s in fams.get(X.family_of(home), []) if s != home] if home else []
    if not sibs:
        return None
    sib = rng.choice(sibs)
    d2 = X.swap_paths(d, home, sib, tokens=True)
    steps2 = [X.swap_paths(s, home, sib, tokens=True) for s in steps]
    v = V.check_text(" ".join(steps2))
    if v["status"] not in ("PASS", "EMPTY"):
        return None
    a, b = (home.split("/")[0], sib.split("/")[0]) if home.startswith("tv-") else (home.rsplit("/", 1)[-1].split(".")[0], sib.rsplit("/", 1)[-1].split(".")[0])
    ta, tb = (a[3:] if a.startswith("tv-") else a).replace("_", "-"), (b[3:] if b.startswith("tv-") else b).replace("_", "-")
    name = ("-".join(tb if w == ta else w for w in src.split("-")) if ta in src.split("-") else f"{src}-{tb}")[:60].rstrip("-")
    if name == src or name in taken:
        name = rename(name, taken | {src}, rng)
    return candidate(name, d2, steps2, reactor, sib, nearest(d2, name, docs), v["status"]), dict(kind="swap", source=src, home=home, sibling=sib, expect="dead")


def plant(n, seed=None, sdir=SDIR, pool=None):
    rng = random.Random(seed if seed is not None else time.time_ns())
    docs = F.load_index()
    taken = {d["name"] for d in docs}
    pool = list(pool if pool is not None else soup_kept())
    rng.shuffle(pool)
    twins, key = [], {}
    kind = 0
    for src in pool:
        if len(twins) >= n:
            break
        made = (duplicate_twin if kind % 2 == 0 else swap_twin)(src, docs, taken | set(key), rng)
        if made:
            c, k = made
            twins.append(c)
            key[c["name"]] = k
            kind += 1
    sdir.mkdir(exist_ok=True)
    num = 1 + max((int(p.stem) for p in sdir.glob("[0-9][0-9][0-9][0-9].json")), default=0)
    (sdir / f"{num:04d}.json").write_text(json.dumps(dict(n=num, seed=seed, twins=twins), indent=1), encoding="utf8", newline="\n")
    (sdir / f"{num:04d}.key.json").write_text(json.dumps(dict(n=num, key=key), indent=1), encoding="utf8", newline="\n")
    print(f"planted {len(twins)} twins in {sdir.name}/{num:04d}.json; the key is in {num:04d}.key.json: do not read it before ruling")
    return num


def open_batch():
    for b in sorted(BATCHES.glob("[0-9][0-9][0-9][0-9].json")):
        if not (BATCHES / (b.stem + ".verdicts.json")).exists():
            return json.loads(b.read_text(encoding="utf8"))
    return None


def show(c):
    return (f"\n=== {c['name']} | {c['reactor']} | {c['object']} | verify {c['verified']} {c.get('format_fail') or ''} near {c.get('near_score', 0):.1f}{' CLOSE TO AN EXISTING SKILL' if c.get('near_flag') else ''}\n"
            f"{c['d']}\n" + "\n".join(c["steps"]) + f"\nmaterial: {c.get('material', '')[:160]}\nmatches: " + " || ".join(m[:90] for m in c["matches"]))


def mix(num, sdir=SDIR, batch=None):
    twins = json.loads((sdir / f"{int(num):04d}.json").read_text(encoding="utf8"))["twins"]
    batch = batch if batch is not None else open_batch()
    cands = list(batch["candidates"]) if batch else []
    allc = cands + twins
    random.Random(int(num)).shuffle(allc)
    head = f"batch {batch['n']} with twins {int(num):04d}: {len(allc)} to rule" if batch else f"no open batch; twins {int(num):04d} alone: {len(allc)} to rule"
    return head + "".join(show(c) for c in allc)


def split(verdicts_path, num, judge="unnamed", sdir=SDIR, scores=SCORES, batch=None):
    vp = pathlib.Path(verdicts_path)
    v = json.loads(vp.read_text(encoding="utf8"))
    key = json.loads((sdir / f"{int(num):04d}.key.json").read_text(encoding="utf8"))["key"]
    batch = batch if batch is not None else open_batch()
    row = score(key, v, judge, batch["n"] if batch else None, scores, num=int(num))
    ruled, by_kind = {t: v[t] for t in key if t in v}, {k: tuple(x) for k, x in row["by_kind"].items()}
    clean = {k: x for k, x in v.items() if k not in key}
    cp = vp.with_name(vp.stem + ".clean.json")
    cp.write_text(json.dumps(clean, indent=1), encoding="utf8", newline="\n")
    lines = [f"twins {int(num):04d}: {row['hits']} of {row['total']} caught by judge {judge}" + (f"; unruled {row['unruled']}" if row["unruled"] else "")]
    lines += [f"  {k}: {h} of {n}" for k, (h, n) in by_kind.items()]
    lines += [f"  KEPT A TWIN: {t} ({key[t]['kind']} of {key[t]['source']}): {ruled[t].get('why', '')}" for t in row["kept_twins"]]
    lines.append(f"clean verdicts without the twins: {cp.name} -> python living.py rule {cp.name}")
    print("\n".join(lines))
    return row


def selftest():
    import tempfile
    ok = {}
    rng = random.Random(11)
    docs = F.load_index()
    taken = {d["name"] for d in docs}
    n1 = rename("errata-class-count", taken, rng)
    ok[f"rename gives a new untaken kebab name ({n1})"] = n1 != "errata-class-count" and n1 not in taken and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)+", n1)
    ok["rename with no synonym rotates the words"] = rename("zq-wq-xq", set(), rng) == "wq-xq-zq"
    pool = soup_kept()
    ok[f"there are kept soup skills with a home object here ({len(pool)})"] = len(pool) >= 10
    fams = X.families()
    src = next(s for s in pool if len(fams.get(X.family_of(X.home_object(X.skill_text(s))), [])) >= 2)  # a home with siblings, in whichever family this checkout has
    c, k = duplicate_twin(src, docs, taken, rng)
    _, d, steps, _ = body(src)
    ok["a duplicate twin keeps the body and lists its source among the matches"] = c["d"] == d and c["steps"] == steps and c["name"] != src and any(m.startswith(src + ":") for m in c["matches"]) and k["expect"] == "dead"
    sw = swap_twin(src, docs, taken, rng)
    ok["a swap twin moves the command to a sibling and still runs there"] = bool(sw) and sw[1]["sibling"] != sw[1]["home"] and all(sw[1]["home"] not in s for s in sw[0]["steps"]) and any(sw[1]["sibling"] in s for s in sw[0]["steps"]) and sw[0]["verified"] in ("PASS", "EMPTY")
    with tempfile.TemporaryDirectory() as td:
        sd = pathlib.Path(td) / "s"
        num = plant(2, seed=4, sdir=sd, pool=[src] + pool[:6])
        twins = json.loads((sd / f"{num:04d}.json").read_text(encoding="utf8"))
        key = json.loads((sd / f"{num:04d}.key.json").read_text(encoding="utf8"))["key"]
        ok["plant writes two twins and a key with a different file for each"] = len(twins["twins"]) == 2 and set(key) == {t["name"] for t in twins["twins"]}
        blind = json.dumps(twins["twins"]) + "\n".join(mix(num, sdir=sd, batch=dict(n=0, candidates=[])).splitlines()[1:])  # the entries and the queue, not the wrapper key or the header count
        ok["the twin entries and the mixed queue carry no mark of which is which"] = not re.search(r"sentinel|twin|\"kind\"|\"source\"|expect", blind)
        sc0 = pathlib.Path(td) / "none.jsonl"
        bdir = pathlib.Path(td) / "batches"
        bdir.mkdir()
        ok["armed: a planted, unscored set is armed"] = armed(sd, sc0, bdir) == num
        real = [dict(name="real-zero", cell="c1234567890123", d="Use this whenever.", steps=["1. Run `wc -l GRAVEYARD.md`."], reactor="free-play", track="general", object="GRAVEYARD.md",
                     lens="TRIZ | a | b", material="tail", format_fail=None, near_score=12.3, near_flag=False, verified="PASS", check="{'status': 'PASS'}", parents=["a", "b"], matches=["a: x", "b: y"])]
        mixed, rode = inject(real, num, random.Random(2), docs, sd, ["TRIZ | a | b", "Kintsugi | c | d"], {}, set())
        tw = [c for c in mixed if c["name"] in rode]
        ok["inject: the twins ride dressed like real candidates (cell id shape, lens, material, near score, check text)"] = (
            len(rode) == 2 and all(re.fullmatch(r"c\d+", c["cell"]) and c["lens"] and c["material"].startswith(" Existing skills near") and c["near_score"] > 0 and c["check"].startswith("{'status'") for c in tw))
        ok["inject: a mixed batch carries no mark of which is which"] = not re.search(r"sentinel|twin|\"kind\"|\"source\"|expect", json.dumps(mixed))
        data = dict(n=7, candidates=mixed, twins=num)
        (bdir / "0007.json").write_text(json.dumps(data), encoding="utf8")
        ok["armed: a set carried by an open batch is not armed again"] = armed(sd, sc0, bdir) is None
        verd = {rode[0]: dict(fate="kept", use=2, fas=1, why="new"), rode[1]: dict(fate="dead", use=1, fas=0, why="copy"), "real-zero": dict(fate="kept", use=2, fas=1, why="ok"), "_judge": "t"}
        clean, row, names2 = score_batch(data, verd, "t", sd, sc0)
        ok["score_batch: scores 1 of 2 on the twins that rode and hands back the real verdicts only"] = row["hits"] == 1 and row["total"] == 2 and row["batch"] == 7 and set(clean) == {"real-zero", "_judge"} and names2 == sorted(rode)
        ok["armed: a scored set is not armed again"] = armed(sd, sc0, bdir) is None
        names = list(key)
        vf = pathlib.Path(td) / "v.json"
        sc = pathlib.Path(td) / "scores.jsonl"
        vf.write_text(json.dumps({names[0]: dict(fate="kept", use=2, fas=1, why="looks new"), names[1]: dict(fate="kept", use=2, fas=1, why="fine"), "real-one": dict(fate="dead", use=0, fas=0, why="")}), encoding="utf8")
        r0 = split(vf, num, judge="test-judge", sdir=sd, scores=sc, batch=dict(n=0, candidates=[]))
        ok["a judge who keeps both twins scores 0 of 2 (the exam can fail)"] = r0["hits"] == 0 and r0["total"] == 2 and r0["kept_twins"] == sorted(names)
        clean = json.loads(vf.with_name("v.clean.json").read_text(encoding="utf8"))
        ok["the clean verdict file holds the real candidate and no twin"] = set(clean) == {"real-one"}
        vf.write_text(json.dumps({names[0]: dict(fate="dead", use=1, fas=0, why="copy of a listed match"), "real-one": dict(fate="dead", use=0, fas=0, why="")}), encoding="utf8")
        r1 = split(vf, num, judge="test-judge", sdir=sd, scores=sc, batch=dict(n=0, candidates=[]))
        ok["a judge who kills a twin scores the hit; an unruled twin is listed, not counted"] = r1["hits"] == 1 and r1["total"] == 1 and r1["unruled"] == [names[1]]
        ok["scores are appended, one row per split"] = len(sc.read_text(encoding="utf8").splitlines()) == 2
    for k_, val in ok.items():
        print(("PASS " if val else "FAIL ") + k_)
    print("SELFTEST " + ("PASS" if all(ok.values()) else f"FAIL ({sum(not v for v in ok.values())})"))
    return all(ok.values())


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: (a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d)
    if not a or a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    if a[0] == "plant":
        plant(int(a[1]), seed=int(opt("--seed")) if opt("--seed") else None)
    elif a[0] == "mix":
        print(mix(a[1]))
    elif a[0] == "split":
        split(a[1], a[2], judge=opt("--judge", "unnamed"))
