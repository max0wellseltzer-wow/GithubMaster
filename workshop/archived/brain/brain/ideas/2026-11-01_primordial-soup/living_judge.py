"""The soup's only judge is a living Claude; Max spot-checks (D203, 2026-11-02). No model is called here.

  python living_judge.py status                  counts: re-judge queue, new candidates waiting, verdicts, spot-checks
  python living_judge.py queue K                 print the next K items to judge: the 627 auto-judged skills first, then new ones
  python living_judge.py decide FILE             apply a living Claude's verdicts, one JSON object per line:
        {"id": "<name>", "verdict": "KEEP|KILL|PILE", "useful": 0-3, "fascinating": 0-3, "why": "<short>", "judge": "<session id>"}
  python living_judge.py spotcheck N             write SPOTCHECK.md: N random verdicts Max has not yet looked at
  python living_judge.py overrule ID KEEP|KILL "why"   Max's word wins; recorded in spotcheck.jsonl

How a session judges: run `queue`, read every item itself in the conversation (no subagent, no script, no API call
decides), write the verdicts file by hand, run `decide`, then commit. KEEP means useful to Max or fascinating to us and
not a same-job duplicate of a match shown. A KILL is only recorded (Max must approve any removal); a kept one gets a
status line naming the living judge. The decide step does not commit.
"""
import importlib.util as u, json, pathlib, random, re, shutil, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
GRAVE = ROOT / "brain/_archive/2026-11-02_soup-killed"
FOSSIL = HERE / "fossil_2026-11-02/auto_judged_skills.jsonl"
PENDING = HERE / "pending.jsonl"
VERDICTS = HERE / "living_verdicts.jsonl"
SPOT = HERE / "spotcheck.jsonl"
LEDGER = HERE / "ledger.jsonl"
PILE = HERE / "brainstorm_pile.md"
OLD = re.compile(r"Method judged by two blind Sonnet judges \([^)]*\)\.")
LIVING = re.compile(r"Method judged by a living Claude \([^)]*\)\.")


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def append(p, row):
    with p.open("a", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")


def decided():
    return {r["id"] for r in jl(VERDICTS)}


def rejudge_queue():
    done = decided()
    return [r["name"] for r in jl(FOSSIL) if r["name"] not in done and (LIB / r["name"] / "SKILL.md").is_file()]


def new_queue():
    done = decided()
    return [r for r in jl(PENDING) if r["name"] not in done]


def finder():
    path = next((p for p in (ROOT / ".claude/skills/librarian/find.py", ROOT / "skill-library/librarian/find.py") if p.is_file()), ROOT / "skill-library/librarian/find.py")
    s = u.spec_from_file_location("find", path)
    m = u.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def body_of(name):
    t = (LIB / name / "SKILL.md").read_text(encoding="utf8", errors="replace")
    desc = next((x[13:] for x in t.splitlines() if x.startswith("description: ")), "")
    steps = [x for x in t.splitlines() if re.match(r"\d+\. ", x)]
    return desc, steps


def fossil_missing():
    """Limit 0: with no fossil the re-judge queue cannot be counted, so say so instead of printing 0 of 0 (issue #74)."""
    return "" if FOSSIL.is_file() else f"re-judge queue MISSING: {FOSSIL} not found, so the queue cannot be counted"


def status():
    vs = jl(VERDICTS)
    if miss := fossil_missing():
        print(f"{miss}; new waiting {len(new_queue())}; verdicts {len(vs)}; spot-checked {len(jl(SPOT))}")
        raise SystemExit(2)
    print(f"re-judge queue {len(rejudge_queue())} of {len(jl(FOSSIL))}; new waiting {len(new_queue())}; verdicts {len(vs)} "
          f"(KEEP {sum(v['verdict'] == 'KEEP' for v in vs)}, KILL {sum(v['verdict'] == 'KILL' for v in vs)}, PILE {sum(v['verdict'] == 'PILE' for v in vs)}); "
          f"spot-checked {len(jl(SPOT))}")


def queue(k):
    if miss := fossil_missing():
        print(miss + "; only new candidates are shown", file=sys.stderr)
    F = finder()
    docs = F.load_index()
    items = [("rejudge", n, *body_of(n)) for n in rejudge_queue()[:k]]
    items += [("new", r["name"], r["d"], r["steps"]) for r in new_queue()[:k - len(items)]]
    for kind, name, desc, steps in items:
        ms = [d for _, d in F.rank(desc + " " + name.replace("-", " "), docs) if d["name"] != name][:3]
        print(f"=== {name}  [{kind}]\n{desc}\n" + "\n".join(steps) + "\nNearest in library: " + " || ".join(f"{m['name']}: {m['desc'][:200]}" for m in ms) + "\n")
    print(f"{len(items)} shown. Write verdicts as JSON lines, then: python living_judge.py decide FILE")


def living_status(v):
    return f"Method judged by a living Claude ({v['judge']}, {v['at'][:10]}; useful {v['useful']}, fascinating {v['fascinating']}; Max spot-checks a sample)."


def keep(name, v, pend):
    d = LIB / name
    if not d.exists() and (GRAVE / name).exists():
        shutil.move(str(GRAVE / name), str(d))
    if not d.exists():
        c = pend[name]
        d.mkdir()
        md = (f"---\nname: {name}\ndescription: {c['d']}\n---\n\n# {name}\n\n" + "\n".join(c["steps"]) +
              f"\n\nBorn from: {c['reactor']}. Lens: {c['lens'].split('|')[0].strip()}. Parents: {', '.join(c['parents'])}.\n\n"
              f"Status: {living_status(v)} Its commands ran, status {c['verified']}{', after one repair' if c.get('repaired') else ''}. Not yet shown to help on a real task.\n")
        (d / "SKILL.md").write_text(md, encoding="utf8", newline="\n")
        sys.path.insert(0, str(LIB / "lineage-ledger"))
        from lineage import record
        record(LIB / "lineage-ledger/LINEAGE.jsonl", name, parents=c["parents"], operator=f"soup:{c['reactor']}", prompt=f"Primordial Soup wave {c['wave']}",
               prompt_date=time.strftime("%Y-%m-%d"), chooser="max")
        return
    s = d / "SKILL.md"
    t = s.read_text(encoding="utf8")
    t2 = OLD.sub(living_status(v), t, count=1)
    if t2 == t:
        t2 = LIVING.sub(living_status(v), t, count=1)
    s.write_text(t2, encoding="utf8", newline="\n")


def kill(name, by_max=False):
    """Max (desktop ruling, 2026-11-02): never delete a kept skill without asking him. A KILL from a living Claude is recorded
    only; a KILL Max gives himself (overrule) is that approval, and the skill moves to the grave folder, never deleted."""
    if by_max and (LIB / name).exists():
        GRAVE.mkdir(parents=True, exist_ok=True)
        shutil.move(str(LIB / name), str(GRAVE / name))


def apply(v, pend, first):
    name = v["id"]
    if v["verdict"] == "KEEP":
        keep(name, v, pend)
    elif v["verdict"] == "KILL":
        kill(name, by_max=v.get("judge") == "Max")
    elif v["verdict"] == "PILE" and name in pend:
        with PILE.open("a", encoding="utf8", newline="\n") as p:
            c = pend[name]
            p.write(f"- {name} | {c['reactor']} | `{c['object']}` | {c['d']}\n")
    if first and name in pend:  # new candidates enter the ledger once, so keep rates count living verdicts
        c = pend[name]
        fate = {"KEEP": "kept", "KILL": "dead", "PILE": "piled"}[v["verdict"]]
        append(LEDGER, dict(name=name, d=c["d"], reactor=c["reactor"], track=c["track"], object=c["object"], wave=c["wave"], fate=fate,
                            judge="living", why=v["why"][:60], fas=v["fascinating"], use=v["useful"], at=v["at"]))  # at: GT538, every ledger row carries a clock


def check(v, known):
    need = {"id", "verdict", "useful", "fascinating", "why", "judge"}
    if not need <= v.keys():
        return f"missing {sorted(need - v.keys())}"
    if v["verdict"] not in ("KEEP", "KILL", "PILE") or not all(isinstance(v[k], int) and 0 <= v[k] <= 3 for k in ("useful", "fascinating")):
        return "verdict must be KEEP, KILL or PILE; scores 0-3"
    if not str(v["judge"]).strip() or re.search(r"sonnet|haiku|opus|fable|auto|script|api", str(v["judge"]), re.I):
        return "judge must name the living session, not a model or a script"
    if v["id"] not in known:
        return "not in the re-judge queue or the pending pile"
    return ""


def decide(path):
    pend = {r["name"]: r for r in jl(PENDING)}
    known = set(rejudge_queue()) | {r["name"] for r in new_queue()}
    done = decided()
    rows = jl(pathlib.Path(path))
    bad = [(v.get("id"), e) for v in rows if (e := check(v, known))]
    if bad:
        raise SystemExit("nothing applied; fix these first: " + "; ".join(f"{i}: {e}" for i, e in bad))
    for v in rows:
        v["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        v["kind"] = "new" if v["id"] in pend else "rejudge"
        apply(v, pend, v["id"] not in done)
        append(VERDICTS, v)
        done.add(v["id"])
    print(f"applied {len(rows)} verdicts")
    status()


def spotcheck(n):
    seen = {r["id"] for r in jl(SPOT)}
    last = {}
    for v in jl(VERDICTS):
        last[v["id"]] = v
    pool = [v for v in last.values() if v["id"] not in seen]
    pick = random.Random(time.time_ns()).sample(pool, min(n, len(pool)))
    L = [f"# Spot-check for Max ({time.strftime('%Y-%m-%d')})", "",
         f"{len(pick)} of {len(pool)} unchecked living verdicts, picked at random. For each, agree or overrule:",
         "`python brain/ideas/2026-11-01_primordial-soup/living_judge.py overrule <name> KEEP|KILL \"why\"`", ""]
    for v in pick:
        where = LIB / v["id"] / "SKILL.md" if (LIB / v["id"]).exists() else GRAVE / v["id"] / "SKILL.md"
        desc, steps = ("", [])
        if where.exists():
            t = where.read_text(encoding="utf8", errors="replace")
            desc = next((x[13:] for x in t.splitlines() if x.startswith("description: ")), "")
            steps = [x for x in t.splitlines() if re.match(r"\d+\. ", x)]
        else:
            c = next((r for r in jl(PENDING) if r["name"] == v["id"]), {})
            desc, steps = c.get("d", ""), c.get("steps", [])
        L += [f"## {v['id']}: {v['verdict']} (useful {v['useful']}, fascinating {v['fascinating']})", f"Judge's reason: {v['why']}", "", desc, "", *steps, ""]
    (HERE / "SPOTCHECK.md").write_text("\n".join(L) + "\n", encoding="utf8", newline="\n")
    for v in pick:
        append(SPOT, dict(id=v["id"], shown=time.strftime("%Y-%m-%d"), verdict=v["verdict"], max=None))
    print(f"wrote SPOTCHECK.md with {len(pick)}")


def overrule(name, verdict, why):
    if verdict not in ("KEEP", "KILL"):
        raise SystemExit("KEEP or KILL")
    prior = [v for v in jl(VERDICTS) if v["id"] == name]
    if not prior:
        raise SystemExit("no living verdict for that name")
    v = dict(prior[-1], verdict=verdict, why=why, judge="Max", at=time.strftime("%Y-%m-%dT%H:%M:%S"), overrule=True)
    apply(v, {r["name"]: r for r in jl(PENDING)}, False)
    append(VERDICTS, v)
    append(SPOT, dict(id=name, shown=time.strftime("%Y-%m-%d"), verdict=prior[-1]["verdict"], max=verdict, why=why))
    print(f"{name}: Max's {verdict} applied")


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    if a[0] == "status":
        status()
    elif a[0] == "queue":
        queue(int(a[1]) if len(a) > 1 else 10)
    elif a[0] == "decide":
        decide(a[1])
    elif a[0] == "spotcheck":
        spotcheck(int(a[1]) if len(a) > 1 else 10)
    elif a[0] == "overrule":
        overrule(a[1], a[2], " ".join(a[3:]))
    else:
        raise SystemExit(__doc__)
