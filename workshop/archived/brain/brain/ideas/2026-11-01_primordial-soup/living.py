"""The soup with a living judge (Max, 2026-11-02): no JUDGE calls here. A batch is written and saved, a living Claude reads it, then rules.
  living.py write              write, verify and save one batch to batches/NNNN.json, then commit and push
                               (the newest planted, unscored twin set from sentinels.py plant rides in the batch, unmarked;
                               Max, 2026-11-15: "mix the sentinels into the next living batch")
  living.py rule FILE          apply verdicts: {"name": {"fate": "kept" or "dead", "use": 0-3, "fas": 0-3, "why": "..."}}
                               (a batch that carries planted twins, sentinels.py: rule scores the judge on them first, writes the
                               score to sentinel_scores.jsonl, and rules the real candidates only; no twin reaches the library)
  living.py recipe FILE WHY    set a new recipe in shuffle.json and log why. Keys: recipe, twist, writer, batch, and optional files and objects lists
  living.py recipe FILE WHY add      run FILE's recipe beside the others (several recipes at once; each batch draws under one)
  living.py recipe NAME WHY retire   stop drawing batches under the parallel recipe NAME (its rows and log lines stay)
                               (recipe words "ecology" and "ab-lens" are new on 2026-11-05: see ecology.py and EMERGENT_2026-11-05.md)
  living.py rate [N]           living keep rate per batch, last N batches
  living.py pulse              vital signs per window and the decline detector's verdict (pulse.py)
  living.py cells N OUT.json   draw N cells and the writer's prompt into OUT.json, for a writer that is not a model call here
                               (a living session, or one isolated subagent per batch); nothing is judged
  living.py ingest CELLS.json TEXT.md [WRITER]   bank a batch written from those cells: the same format gate, verify
                               run and nearest-match lookup as write, saved to batches/NNNN.json for a living judge
"""
import importlib.util as u, json, pathlib, random, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE  # the code's own folder; HERE is the data folder, which a test may point elsewhere
s = u.spec_from_file_location("forge2", HERE / "forge2.py")
F2 = u.module_from_spec(s)
s.loader.exec_module(F2)
ROOT, LIB = F2.ROOT, F2.LIB
BATCHES = HERE / "batches"
GLOB = "[0-9][0-9][0-9][0-9].json"
NEAR = 48.4  # flags 42% of old duplicate deaths and 3% of kept, on 150 of each: a mark for the judge, never a kill
sys.stdout.reconfigure(encoding="utf8", errors="replace")


def git(*a):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace", stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout + r.stderr).strip()


def save(paths, msg):
    git("add", *paths)
    print(git("commit", "-q", "-m", msg, "--", *paths)[1][:200])
    branch = git("rev-parse", "--abbrev-ref", "HEAD")[1]
    if branch in ("main", "master"):
        print(git("push", "origin", "HEAD:main")[1][-120:])
    else:  # 2026-11-05: a session on a work branch commits here and pushes its own branch itself; only main pushes itself
        print(f"on branch {branch}: committed, not pushed")


def rel(p):
    return pathlib.Path(p).relative_to(ROOT).as_posix()


def write():
    if (HERE / "STOP").exists():
        return print("STOP file")
    cells, st, prompt, docs = draw(st_batch=None)
    r = F2.X.call(prompt, st["writer"])
    bank(cells, st, r["text"], r["cost"], st["writer"], docs)


def draw(st_batch=None):
    """Draw a batch of cells from the soup and build the writer's prompt. Shared by write (a model call) and cells (no call)."""
    fx = {k: v for k, v in F2.facts_all().items() if (ROOT / k).exists()}  # only objects present in this checkout: a command on a missing file would fail for no reason
    dk = F2.decks()
    rng = random.Random(time.time_ns())
    st = F2.state(rng)  # with parallel recipes, the one this batch draws under (its name is saved with the batch)
    if st.get("files"):
        F2.harness_file = lambda r, real=F2.harness_file: real(r) if False else (lambda p: f"`{p}`: " + (ROOT / p).read_text(encoding="utf8", errors="replace").split("---")[-1].strip()[:400])(r.choice(st["files"]))
    if st.get("objects"):
        F2.new_object = lambda r: r.choice(st["objects"])
    cells = F2.make_cells(st_batch or st["batch"], rng, fx, dk, st)
    docs = F2.F.load_index()
    for c in cells:  # writers see what already exists; nothing here judges or kills
        near = [d for _, d in F2.F.rank(c["object"].replace("/", " ").replace("-", " ") + " " + c["facts"][:200], docs)][:3]
        c["material"] += " Existing skills near this object, so do a different job from each: " + " || ".join(f"{d['name']}: {d['desc'][:110]}" for d in near)
    ctext = "\n\n".join(f"Cell {c['cell']}\nObject: `{c['object']}`\nFacts: {c['facts']}\nJob: {F2.INSTR[c['reactor']]} {c['material']}\nLens: {c['lens']}" for c in cells)
    bans = F2.BANS.read_text(encoding="utf8").strip() if F2.BANS.exists() else ""
    prompt = F2.PROMPT.format(cells=ctext, bans=(" Also avoid these habits, which recent winners overuse: " + bans.replace("\n", "; ")) if bans else "", edits=F2.edits() + st["twist"])
    return cells, st, prompt, docs


def bank(cells, st, text, cost, writer, docs=None):
    """Format gate, verify run and nearest matches for every candidate in a writer's text, then save the batch for a living judge."""
    docs = docs or F2.F.load_index()
    by_id = {c["cell"]: c for c in cells}
    taken = {d["name"] for d in docs}
    out = []
    for c in F2.parse(text):
        cell = by_id.get(c["cell"])
        if not cell:
            continue
        bad = F2.format_fail(c, taken | {x["name"] for x in out})
        v = dict(status="NOT RUN") if bad else F2.V.check_text(" ".join(c["steps"]))
        ranked = F2.F.rank(c["d"] + " " + c["name"].replace("-", " "), docs)[:3]
        ms = [d for _, d in ranked]
        score = ranked[0][0] if ranked else 0
        out.append(dict(c, reactor=cell["reactor"], track=cell["track"], object=cell["object"], lens=cell["lens"], material=cell["material"], format_fail=bad, near_score=score, near_flag=score > NEAR, verified=v.get("status"), check=str(v)[:1500],
                        parents=[d["name"] for d in ms][:2], matches=[f"{m['name']}: {m['desc'][:200]}" for m in ms]))
    SN = F2.load_mod("sentinels", SRC / "sentinels.py")
    tw = SN.armed(HERE / "sentinels", HERE / "sentinel_scores.jsonl", BATCHES)
    twin_names = []
    if tw is not None:  # planted twins ride unmarked; rule() scores the judge on them and keeps them out of the library
        out, twin_names = SN.inject(out, tw, random.Random(time.time_ns()), docs, HERE / "sentinels", F2.decks()["lenses"], F2.facts_all(), taken)
    BATCHES.mkdir(exist_ok=True)
    n = 1 + max((int(b.stem) for b in BATCHES.glob(GLOB)), default=0)
    f = BATCHES / f"{n:04d}.json"
    f.write_text(json.dumps(dict(n=n, recipe=st, cost=cost, writer=writer, candidates=out, **({"twins": tw} if twin_names else {})), indent=1), encoding="utf8", newline="\n")
    save([rel(f), rel(HERE / "raw_output.jsonl")], f"Soup batch {n}: written by {writer}, verified and saved, awaiting a living judge")
    print(f, "cost", cost, "candidates", len(out), f"(of which {len(twin_names)} planted twins, set {tw:04d}; rule them as one queue)" if twin_names else "")
    for c in out:
        print(f"\n=== {c['name']} | {c['reactor']} | {c['object']} | verify {c['verified']} {c['format_fail'] or ''} near {c['near_score']:.1f}{' CLOSE TO AN EXISTING SKILL' if c['near_flag'] else ''}\n{c['d']}\n" + "\n".join(c["steps"]) + f"\nmaterial: {c['material'][:160]}\nmatches: " + " || ".join(m[:90] for m in c["matches"]))


def cells(n, out):
    """Max, 2026-11-02: no judge is a model call. The writer need not be one either: this draws N cells and the exact
    prompt write() would send, so a living session or one isolated subagent per batch can write the skills."""
    if (HERE / "STOP").exists():
        return print("STOP file")
    cs, st, prompt, _ = draw(int(n))
    pathlib.Path(out).write_text(json.dumps(dict(recipe=st, cells=cs, prompt=prompt), indent=1), encoding="utf8", newline="\n")
    print(out, len(cs), "cells; the writer's prompt is inside; bank the answer with: living.py ingest", out, "ANSWER.md WRITER")


def ingest(cells_file, text_file, writer="living-session"):
    """Bank a batch written from cells(): saved raw first (Max: soup output is always saved), then the same gate as write()."""
    d = json.loads(pathlib.Path(cells_file).read_text(encoding="utf8"))
    text = pathlib.Path(text_file).read_text(encoding="utf8", errors="replace")
    with (HERE / "raw_output.jsonl").open("a", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(dict(t=time.time(), model=writer, cost=0, prompt=d["prompt"], text=text)) + "\n")
    bank(d["cells"], d["recipe"], text, 0, writer)


def rule(path):
    v = json.loads(pathlib.Path(path).read_text(encoding="utf8"))
    open_b = [b for b in sorted(BATCHES.glob(GLOB)) if not (BATCHES / (b.stem + ".verdicts.json")).exists()]
    b = open_b[0]
    data = json.loads(b.read_text(encoding="utf8"))
    judge = v.get("_judge") or "living session"
    twin_names, row = [], None
    if data.get("twins") is not None:  # planted twins: score the judge on them, then rule the real candidates only
        SN = F2.load_mod("sentinels", SRC / "sentinels.py")
        v, row, twin_names = SN.score_batch(data, v, judge, HERE / "sentinels", HERE / "sentinel_scores.jsonl")
        print(f"twins {int(data['twins']):04d}: {row['hits']} of {row['total']} caught by {judge}" + (f"; KEPT A TWIN: {', '.join(row['kept_twins'])}" if row["kept_twins"] else "")
              + (f"; unruled: {', '.join(row['unruled'])}" if row["unruled"] else ""))
    real = [c for c in data["candidates"] if c["name"] not in set(twin_names)]
    names = {c["name"] for c in real}
    assert names == {k for k in v if not k.startswith("_")}, (names ^ {k for k in v if not k.startswith("_")})
    made, paths = [], []
    wave = "living"
    with F2.LEDGER.open("a", encoding="utf8", newline="\n") as led:
        for c in real:
            w = v[c["name"]]
            base = dict(name=c["name"], d=c["d"], reactor=c["reactor"], track=c["track"], object=c["object"], wave=wave, judge="living", batch=data["n"], why=w["why"], use=w["use"], fas=w["fas"], fate=w["fate"], lens=c.get("lens", ""))
            if w["fate"] == "kept":
                if F2.KEY.search(" ".join(c["steps"])):
                    base["fate"], base["why"] = "dead", "looked like a secret"
                else:
                    d = LIB / c["name"]
                    d.mkdir()
                    (d / "SKILL.md").write_text(f"---\nname: {c['name']}\ndescription: {c['d']}\n---\n\n# {c['name']}\n\n" + "\n".join(c["steps"]) + f"\n\nBorn from: {c['reactor']}. Parents: {', '.join(c['parents'])}.\n\nStatus: Read and kept by a living Claude (useful {w['use']}, fascinating {w['fas']}): {w['why']}. Commands checked, status {c['verified']}. Not yet shown to help on a real task.\n", encoding="utf8", newline="\n")
                    F2.record(LIB / "lineage-ledger/LINEAGE.jsonl", c["name"], parents=c["parents"], operator=f"soup:{c['reactor']}", prompt="Primordial Soup, living judge", prompt_date=time.strftime("%Y-%m-%d"), chooser="max")
                    made.append(c["name"])
            led.write(json.dumps(base) + "\n")
    vf = BATCHES / (b.stem + ".verdicts.json")
    vf.write_text(json.dumps(v, indent=1), encoding="utf8", newline="\n")
    with (HERE / "living_verdicts.jsonl").open("a", encoding="utf8", newline="\n") as lv:  # so living_judge.py spotcheck and overrule reach these verdicts too
        for c in real:
            w = v[c["name"]]
            lv.write(json.dumps(dict(id=c["name"], verdict="KEEP" if w["fate"] == "kept" else "KILL", useful=w["use"], fascinating=w["fas"], why=w["why"][:120], judge=judge, at=time.strftime("%Y-%m-%dT%H:%M:%S"), kind="new", batch=data["n"])) + "\n")
    save([rel(vf), rel(F2.LEDGER), rel(LIB / "lineage-ledger/LINEAGE.jsonl"), rel(HERE / "living_verdicts.jsonl")] + ([rel(HERE / "sentinel_scores.jsonl")] if twin_names else []) + [f"skill-library/{n}" for n in made],
         f"Soup batch {data['n']}: living judge kept {len(made)} of {len(names)}" + (f", scored {row['hits']} of {row['total']} on planted twins" if twin_names else ""))
    rate()


def recipe(path, why, mode="main"):
    """mode main: replace the main recipe (the parallel ones stay). add: run this one beside the others. retire: path
    names a recipe (its "name"); it stops drawing batches, and its rows and log lines stay."""
    st = F2.state()
    fates = [r for r in F2.ledger() if r.get("fate")]
    if mode in ("add", "retire"):
        par = list(st.get("parallel", []))
        if mode == "add":
            extra = json.loads(pathlib.Path(path).read_text(encoding="utf8"))
            extra.setdefault("name", f"recipe-{st['n']}-p{len(par) + 1}")
            if any(r["name"] == extra["name"] for r in F2.recipes(st)):
                raise SystemExit(f"a recipe named {extra['name']!r} is already active")
            par.append({k: extra[k] for k in F2.RECIPE_KEYS if k in extra})
            what = f"added {extra['name']}"
        else:
            keep = [r for r in par if r.get("name") != path]
            if len(keep) == len(par):
                raise SystemExit(f"no parallel recipe named {path!r} (the main recipe is replaced with mode main)")
            par, what = keep, f"retired {path}"
        st = dict(st, parallel=par)
        F2.STATE.write_text(json.dumps(st), encoding="utf8", newline="\n")
        with (HERE / "shuffle_log.jsonl").open("a", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(dict(n=st["n"], at=len(fates), parallel=par, change=what, why=why, judge="living")) + "\n")
        save([rel(F2.STATE), rel(HERE / "shuffle_log.jsonl")], f"Soup recipes: {what}: {why[:60]}")
        return
    new = json.loads(pathlib.Path(path).read_text(encoding="utf8"))
    par = st.get("parallel")
    st = dict(n=st["n"] + 1, at=len(fates), low=st["low"], recipe=new.get("recipe", []), twist=new.get("twist", ""), writer=new.get("writer", F2.SONNET), batch=new.get("batch", F2.BATCH), files=new.get("files", []), objects=new.get("objects", []))
    if par:
        st["parallel"] = par
    F2.STATE.write_text(json.dumps(st), encoding="utf8", newline="\n")
    with (HERE / "shuffle_log.jsonl").open("a", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(dict(st, why=why, judge="living")) + "\n")
    save([rel(F2.STATE), rel(HERE / "shuffle_log.jsonl")], f"Soup shuffle {st['n']}: {why[:70]}")


def rate(n=12):
    rows = [r for r in F2.ledger() if r.get("judge") == "living" and r.get("batch") is not None]  # living_judge.py rows carry no batch
    for b in sorted({r["batch"] for r in rows})[-int(n):]:
        x = [r for r in rows if r["batch"] == b]
        k = sum(r["fate"] == "kept" for r in x)
        print(f"batch {b}: kept {k}/{len(x)}, use {sum(r['use'] for r in x) / len(x):.1f}, fas {sum(r['fas'] for r in x) / len(x):.1f}")


if __name__ == "__main__":
    a = sys.argv[1:]
    dict(write=write, rule=rule, recipe=recipe, rate=rate, cells=cells, ingest=ingest, pulse=lambda: print(F2.load_mod("pulse", HERE / "pulse.py").report()))[a[0]](*a[1:])
