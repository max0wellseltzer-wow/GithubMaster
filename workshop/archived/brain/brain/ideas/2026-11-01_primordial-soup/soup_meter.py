"""soup_meter: measures the soup's size and novelty. Appends one JSON line per measurement to METER.jsonl, so
before and after are both on disk. Preregistered in GROWTH_PREREG_2026-11-05.md. Reads only; calls no model.

  soup_meter.py size              ingredients: objects + deck rows + reactor instructions, by deck
  soup_meter.py novelty [FROM]    N1 distinct reactions (after dedupe), N2 reactions fired in the ledger,
                                  N3 nearest-library score of batch candidates from batch FROM (default 1) on
  soup_meter.py nn [N]            nearest-neighbour score of kept soup skills against the library, itself excluded
                                  (N skills, default all; cached in soup2/nn_kept.json)
  soup_meter.py all LABEL         size + novelty, appended to METER.jsonl under LABEL
"""
import importlib.util as u, json, pathlib, re, statistics, sys, time

HERE = pathlib.Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf8", errors="replace")
s = u.spec_from_file_location("forge2", HERE / "forge2.py")
F2 = u.module_from_spec(s)
s.loader.exec_module(F2)
METER = HERE / "METER.jsonl"
NN = HERE / "soup2/nn_kept.json"
NEAR = 48.4


def facts():
    return F2.facts_all() if hasattr(F2, "facts_all") else json.loads(F2.FACTS.read_text(encoding="utf8"))


def size():
    fx = facts()
    dk = F2.decks()
    decks = {k: len(v) for k, v in dk.items()}
    out = dict(objects=len(fx), decks=decks, deck_rows=sum(decks.values()), reactors=len(F2.INSTR))
    out["total"] = out["objects"] + out["deck_rows"] + out["reactors"]
    return out


def reaction_key(name, instr):
    """(source, verb): the dedupe the preregistration names. Source = the file or register id the instruction
    names, else its own name; verb = the first word of the instruction."""
    src = getattr(F2, "REACTOR_SOURCES", {}).get(name)
    if not src:
        m = re.search(r"\(([^()]*\.(?:md|py|txt))\)", instr) or re.search(r"`([^`]+)`", instr)
        src = m.group(1) if m else name
    verb = re.sub(r"[^a-z]", "", instr.split()[0].lower()) if instr.split() else ""
    return src, verb


def novelty(batch_from=1):
    rows = [r for r in F2.ledger() if r.get("fate")]
    keys = {reaction_key(k, v) for k, v in F2.INSTR.items()}
    n1 = dict(instructions=len(F2.INSTR), distinct_after_dedupe=len(keys))
    n2 = dict(reactors_fired=len({r["reactor"] for r in rows}), decided=len(rows), objects_touched=len({r["object"] for r in rows}),
              reactor_object_pairs=len({(r["reactor"], r["object"]) for r in rows}))
    scores, lenses, n = [], set(), 0
    for b in sorted((HERE / "batches").glob("[0-9][0-9][0-9][0-9].json")):
        d = json.loads(b.read_text(encoding="utf8"))
        if d.get("n", 0) < batch_from or "candidates" not in d:
            continue
        for c in d["candidates"]:
            n += 1
            if c.get("near_score") is not None:
                scores.append(c["near_score"])
            if c.get("lens"):
                lenses.add(c["lens"][:60])
    n3 = dict(batches_from=batch_from, candidates=n, scored=len(scores), lenses=len(lenses))
    if scores:
        n3.update(mean=round(statistics.mean(scores), 2), median=round(statistics.median(scores), 2), under_near=round(sum(x < NEAR for x in scores) / len(scores), 3))
    if NN.exists():
        kept = json.loads(NN.read_text(encoding="utf8"))
        v = [x["score"] for x in kept.values()]
        n3["kept_population"] = dict(n=len(v), mean=round(statistics.mean(v), 2), median=round(statistics.median(v), 2), under_near=round(sum(x < NEAR for x in v) / len(v), 3))
    return dict(N1=n1, N2=n2, N3=n3)


def nn(limit=None):
    """Each kept soup skill ranked against the library with itself left out. The score is the finder's top match."""
    docs = F2.F.load_index()
    names = [r["name"] for r in F2.ledger() if r.get("fate") == "kept" and (F2.LIB / r["name"] / "SKILL.md").is_file()]
    names = names[: int(limit)] if limit else names
    out = {}
    for i, name in enumerate(names):
        me = next((d for d in docs if d["name"] == name), None)
        if not me:
            continue
        others = [d for d in docs if d["name"] != name]
        r = F2.F.rank(me["desc"] + " " + name.replace("-", " "), others)[:1]
        out[name] = dict(score=round(r[0][0], 2), nearest=r[0][1]["name"]) if r else dict(score=0, nearest="")
        if i % 100 == 0:
            print(i, name, out[name], flush=True)
    NN.parent.mkdir(exist_ok=True)
    NN.write_text(json.dumps(out, indent=0), encoding="utf8", newline="\n")
    v = [x["score"] for x in out.values()]
    print(f"kept skills {len(v)}: nearest-neighbour mean {statistics.mean(v):.2f}, median {statistics.median(v):.2f}, under NEAR {sum(x < NEAR for x in v) / len(v):.3f}")


def main(a):
    if not a or a[0] == "size":
        print(json.dumps(size(), indent=1))
    elif a[0] == "novelty":
        print(json.dumps(novelty(int(a[1]) if len(a) > 1 else 1), indent=1))
    elif a[0] == "nn":
        nn(a[1] if len(a) > 1 else None)
    elif a[0] == "all":
        row = dict(t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), label=a[1] if len(a) > 1 else "", size=size(), novelty=novelty(int(a[2]) if len(a) > 2 else 1))
        with METER.open("a", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
