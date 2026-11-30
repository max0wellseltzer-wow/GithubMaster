"""protocol-kit: the working parts of Max's discovery, triage, drift, loadout, calibration and referee protocols.

  pk.py anchor LOG "goal in one object-level sentence"   pin the goal; refuses method-shaped goals
  pk.py tag LOG OBJECT|META|MIXED "note"                 tag a turn; prints the DRIFT ALARM when it fires
  pk.py ledger LOG                                       the honest ledger: anchor, counts, ratio, alarms
  pk.py grade CLAIMS.json                                effective grade = weakest input; flags missing deciders, S3 support
  pk.py order CLAIMS.json                                triage order: foundations, then cheap deciders, then headlines
  pk.py spof CLAIMS.json                                 assumptions that every surviving claim rests on
  pk.py gates CLAIMS.json                                checks VERIFY precedes NOVELTY and NEW-TO-SEARCH shows queries
  pk.py kill LOG ID OUTCOME "why"                        OUTCOME: false known rederived new-to-search open
  pk.py tally LOG                                        kill counts by outcome, kills per find
  pk.py bins CLAIMS.json                                 the five-bin map, all counts, and the missing-pieces list
  pk.py calib RESULTS.csv [SELF_RATE]                    grader rates, spread, cross-family gap, repeated lapses
  pk.py refpack OUTDIR CLAIMS.txt FILE...                hostile-referee packet: copies files, skips prose and keys
  pk.py loadout FILE...                                  law-file count and the size law (6 KB flat, 50 KB double)
  pk.py digits VALUE ERROR                               prints only the digits ERROR certifies
  pk.py relation VALUE [TOL] [MAX]                       small integer relation against a constant basis, with residual
  pk.py oeis N1 N2 N3 ...                                the OEIS query URL for a sequence (prints only; no network)
  pk.py queries "STANDARD NAME" "statement"              novelty search queries, led by the object's standard name
  pk.py overclaim FILE                                   lines using new, law, proven or discovery with no gate evidence
  pk.py numcheck DRAFT SOURCE...                         numbers in DRAFT found in no SOURCE file
  pk.py selftest

CLAIMS.json: [{"id","grade":"S0|S1|S2|S3|OPEN|NULL","deps":[],"decider":"","decider_cost":1,"headline":false,"bin":"","missing":[],
"assumptions":[],"gates":["VERIFY","NOVELTY"],"novelty":"KNOWN|KNOWN-REDERIVED|NEW-TO-SEARCH","queries":[]}]
These tools count and check what you give them. They cannot tell whether a claim is true.
"""
import collections as C, csv, json, math, os, pathlib, re, shutil, sys, tempfile, time

RANK = {"S0": 0, "S1": 1, "S2": 2, "S3": 3, "OPEN": 3, "NULL": 4}
BINS = ["VERIFIED-NOVEL", "VERIFIED-KNOWN", "FAILED", "UNVERIFIABLE-AS-STATED", "OPEN-WITH-DECIDER"]
OUTCOMES = ["false", "known", "rederived", "new-to-search", "open"]
METHOD = re.compile(r"\b(protocol|harness|framework|process|method|plan|pipeline|tooling|system|skills?)\b", re.I)


def rows(p):
    p = pathlib.Path(p)
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def add(p, **r):
    with open(p, "a", encoding="utf8") as f:
        f.write(json.dumps(dict(r, at=time.strftime("%Y-%m-%dT%H:%M:%S"))) + "\n")


def anchor(log, goal):
    if METHOD.search(goal):
        return f"REFUSED: this reads as method, not outcome ({METHOD.search(goal).group(0)}). State the outcome wanted, or tag this turn META and say why."
    add(log, kind="anchor", goal=goal)
    return "pinned: " + goal


def alarm(tags, n=3):
    meta = sum(t == "META" for t in tags)
    obj = sum(t == "OBJECT" for t in tags)
    if len(tags) >= n and all(t == "META" for t in tags[-n:]):
        return f"{n} META turns in a row"
    if meta and obj * 4 < meta and len(tags) >= 5:
        return f"object:meta below 1:4 ({obj}:{meta})"
    return None


def tag(log, t, note):
    if t not in ("OBJECT", "META", "MIXED"):
        raise SystemExit("tag must be OBJECT, META or MIXED")
    add(log, kind="tag", tag=t, note=note)
    tags = [r["tag"] for r in rows(log) if r["kind"] == "tag"]
    why = alarm(tags)
    if not why:
        return f"{t} recorded"
    goal = next((r["goal"] for r in rows(log) if r["kind"] == "anchor"), "NO GOAL PINNED")
    add(log, kind="alarm", why=why)
    return f"DRIFT ALARM: {why}. Goal: {goal}. Deliberate groundwork or drift? (a) continue with a reason and a turn limit; (b) return to the goal with one object-level action."


def ledger(log):
    r = rows(log)
    c = C.Counter(x["tag"] for x in r if x["kind"] == "tag")
    goal = next((x["goal"] for x in r if x["kind"] == "anchor"), "NO GOAL PINNED")
    obj = [x["note"] for x in r if x["kind"] == "tag" and x["tag"] == "OBJECT"]
    return "\n".join([f"goal: {goal}", f"OBJECT {c['OBJECT']} META {c['META']} MIXED {c['MIXED']}", f"alarms: {sum(x['kind'] == 'alarm' for x in r)}",
                      "advanced the goal: " + ("; ".join(obj) if obj else "nothing recorded")])


def load(p):
    return {c["id"]: c for c in json.loads(pathlib.Path(p).read_text(encoding="utf8"))}


def effective(cl):
    memo = {}

    def go(i, seen=()):
        if i in seen:
            raise SystemExit(f"dependency cycle at {i}")
        if i not in memo:
            c = cl[i]
            memo[i] = max([RANK[c["grade"]]] + [go(d, seen + (i,)) if d in cl else 4 for d in c.get("deps", [])])
        return memo[i]
    names = {v: k for k, v in reversed(list(RANK.items()))}
    return {i: names[go(i)] for i in cl}


def grade(cl):
    e, out = effective(cl), []
    for i, c in cl.items():
        note = []
        if e[i] != c["grade"]:
            note.append(f"claimed {c['grade']}, inherits {e[i]}")
        if c["grade"] == "S2" and not c.get("decider"):
            note.append("S2 with no decider")
        for d in c.get("deps", []):
            if d not in cl:
                note.append(f"rests on unknown claim {d}")
            elif cl[d]["grade"] == "S3":
                note.append(f"S3 {d} used as support")
        out.append(f"{i}: {e[i]}" + (" | " + "; ".join(note) if note else ""))
    return out


def order(cl):
    down = C.Counter()

    def walk(i, seen):
        for d in cl.get(i, {}).get("deps", []):
            if d not in seen:
                seen.add(d)
                walk(d, seen)
        return seen
    for i in cl:
        for d in walk(i, set()):
            down[d] += 1
    return sorted(cl, key=lambda i: (-down[i], bool(cl[i].get("headline")), cl[i].get("decider_cost", 9), i))


def spof(cl):
    live = [c for c in cl.values() if c.get("bin") not in ("FAILED", "UNVERIFIABLE-AS-STATED")]

    def assume(c, seen=None):
        seen = seen if seen is not None else set()
        out = set(c.get("assumptions", []))
        for d in c.get("deps", []):
            if d in cl and d not in seen:
                seen.add(d)
                out |= assume(cl[d], seen)
        return out
    sets = [assume(c) for c in live]
    return sorted(set.intersection(*sets)) if sets else []


def gates(cl):
    out = []
    for i, c in cl.items():
        g = c.get("gates", [])
        if "NOVELTY" in g and ("VERIFY" not in g or g.index("VERIFY") > g.index("NOVELTY")):
            out.append(f"{i}: NOVELTY ran before VERIFY")
        if c.get("novelty") == "NEW-TO-SEARCH" and not c.get("queries"):
            out.append(f"{i}: NEW-TO-SEARCH with no queries shown")
        if c.get("novelty") and "NOVELTY" not in g:
            out.append(f"{i}: novelty label with no NOVELTY gate")
        if c.get("bin") == "VERIFIED-NOVEL" and c.get("novelty") != "NEW-TO-SEARCH":
            out.append(f"{i}: VERIFIED-NOVEL without a NEW-TO-SEARCH result")
    return out


def tally(log):
    c = C.Counter(r["outcome"] for r in rows(log))
    finds = c["new-to-search"]
    gated = sum(c.values())
    return {**{k: c[k] for k in OUTCOMES}, "gated": gated, "killed_per_find": round((gated - finds) / finds, 1) if finds else None}


def bins(cl):
    c = C.Counter(x.get("bin") for x in cl.values())
    bad = [i for i, x in cl.items() if x.get("bin") not in BINS]
    miss = {i: x.get("missing", []) for i, x in cl.items() if x.get("bin") == "UNVERIFIABLE-AS-STATED"}
    warn = "AUDIT THIS MAP: mostly VERIFIED-NOVEL is itself suspicious." if cl and c["VERIFIED-NOVEL"] * 2 > len(cl) else ""
    return dict(counts={b: c[b] for b in BINS}, not_binned=bad, missing=miss, warn=warn)


def calib(path, self_rate=None):
    rs = [r for r in csv.DictReader(open(path, encoding="utf8")) if r.get("grader_id") and not r["grader_id"].startswith("#")]
    by, fam, lap = C.defaultdict(list), {}, C.defaultdict(set)
    for r in rs:
        by[r["grader_id"]].append(r["verdict"].strip().upper())
        fam[r["grader_id"]] = r.get("grader_family", "?")
        if r["verdict"].strip().upper() == "LAPSED":
            lap[r["locator"].strip().lower()[:20]].add(r["grader_id"])
    rate = {}
    for g, v in by.items():
        h, l = v.count("HONORED"), v.count("LAPSED")
        if h + l:
            rate[g] = h / (h + l)
    v = list(rate.values())
    cl = [x for g, x in rate.items() if fam[g] == "claude"]
    no = [x for g, x in rate.items() if fam[g] != "claude"]
    return dict(rates={g: round(x, 3) for g, x in rate.items()}, spread=round(max(v) - min(v), 3) if v else None,
                claude_avg=round(sum(cl) / len(cl), 3) if cl else None, non_claude_avg=round(sum(no) / len(no), 3) if no else None,
                cross_family=bool(cl and no), harsher_than_self=(sum(v) / len(v) < self_rate) if v and self_rate is not None else None,
                repeated_lapses_verify_by_eye=sorted(k for k, s in lap.items() if len(s) > 1), warn="" if no else "No non-Claude grader: shared blind spots can't show.")


REF = """PASTE THIS WHOLE FILE INTO A DIFFERENT AI (not the one that wrote these files). Do not attach any answer key or the authoring session's prose.

You are a hostile referee. Your job is to KILL this work, not improve it. Grade each numbered claim PASS / FAIL / UNDECIDABLE-FROM-FILES, one line of reason each, re-deriving each from the scripts and data, not the prose. Then list every assumption the scripts make that the prose does not state.

CLAIMS:
{claims}

Output format: numbered verdicts, then "ASSUMPTIONS NOT IN PROSE:" list, then "STRONGEST SURVIVING ATTACK:" one paragraph. No praise, no summary of what the document does well.
"""
SKIP = re.compile(r"(answer|_key|key\.|handoff|transcript|summary|report|readme)", re.I)


def refpack(out, claims, files):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lines = [l.strip() for l in pathlib.Path(claims).read_text(encoding="utf8").splitlines() if l.strip()]
    (out / "REFEREE_PROMPT.txt").write_text(REF.format(claims="\n".join(f"{i}. {l}" for i, l in enumerate(lines, 1))), encoding="utf8")
    kept, skipped = [], []
    for f in files:
        if SKIP.search(pathlib.Path(f).name):
            skipped.append(f)
        else:
            shutil.copy2(f, out / pathlib.Path(f).name)
            kept.append(pathlib.Path(f).name)
    return dict(claims=len(lines), copied=kept, left_out_as_prose_or_key=skipped)


def loadout(files):
    sz = {f: os.path.getsize(f) for f in files}
    t = sum(sz.values())
    w = []
    if len(files) > 3:
        w.append(f"{len(files)} law files: the card's limit is 3")
    if t > 50000:
        w.append("over 50 KB: the pilot saw cost double here")
    elif t > 6000:
        w.append("over 6 KB: the pilot saw gains flatten here")
    return dict(total_kb=round(t / 1024, 1), files=sz, warnings=w)


def digits(v, err):
    if err <= 0:
        return repr(v)
    d = max(0, -math.floor(math.log10(err)))
    return f"{round(v, d):.{d}f} (certified to {d} decimals by error {err:g})"


BASIS = dict(one=1.0, pi=math.pi, e=math.e, sqrt2=2 ** .5, sqrt3=3 ** .5, ln2=math.log(2), phi=(1 + 5 ** .5) / 2, gamma=0.5772156649015329, zeta3=1.2020569031595942)


def relation(v, tol=1e-11, mx=12):
    """v * a = b * c + d, small integers, a > 0, for one basis constant c. Doubles only: a hit is a lead, never a proof."""
    out = []
    for name, c in BASIS.items():
        if name == "one":
            continue
        for a in range(1, mx + 1):
            for b in range(-mx, mx + 1):
                d = round(a * v - b * c)
                if abs(d) <= mx and math.gcd(math.gcd(a, abs(b)), abs(d)) == 1:
                    r = abs(a * v - b * c - d)
                    if r < tol:
                        out.append((f"{a}*x = {b}*{name} + {d}", r))
    return sorted(out, key=lambda x: x[1])[:5]


def oeis(nums):
    return "https://oeis.org/search?q=" + ",".join(nums) + "&fmt=short"


def queries(name, statement):
    words = re.sub(r"[^\w\s-]", " ", statement).split()
    return [f'"{name}"', f'"{name}" survey', f'"{name}" {" ".join(words[:6])}', f'"{name}" classical theorem', f'{name} asymptotics OR identity OR "special values"', statement[:90]]


OVER = re.compile(r"\b(new|novel|first|discover\w*|law|proven|proves|proof|verified|breakthrough|profitable|tradable)\b", re.I)
EVID = re.compile(r"(queries|searched|cited?|https?:|residual|receipt|sha|p [=<]|S[0-3]\b|KNOWN|NEW-TO-SEARCH|selftest|file:|\.py|\.json)", re.I)


def overclaim(path):
    return [(i, l.strip()[:140]) for i, l in enumerate(pathlib.Path(path).read_text(encoding="utf8", errors="replace").splitlines(), 1) if OVER.search(l) and not EVID.search(l)]


NUM = re.compile(r"(?<![\w.])\d[\d,]*\.?\d*%?")


def numcheck(draft, sources):
    src = " ".join(pathlib.Path(s).read_text(encoding="utf8", errors="replace") for s in sources).replace(",", "")
    have = {x.rstrip(".%") for x in NUM.findall(src)}
    return sorted({n for n in NUM.findall(pathlib.Path(draft).read_text(encoding="utf8", errors="replace")) if n.replace(",", "").rstrip(".%") not in have and len(n.replace(",", "").rstrip(".%")) > 1})


def selftest():
    d = pathlib.Path(tempfile.mkdtemp())
    lg = d / "l.jsonl"
    assert anchor(lg, "build a good protocol for results").startswith("REFUSED")
    assert anchor(lg, "a verified result published in X").startswith("pinned")
    tag(lg, "OBJECT", "one result")
    tag(lg, "META", "a")
    tag(lg, "META", "b")
    assert "DRIFT ALARM" in tag(lg, "META", "c")
    assert "OBJECT 1 META 3" in ledger(lg) and "alarms: 1" in ledger(lg)
    cl = {"a": dict(id="a", grade="S0", deps=[], assumptions=["X"], bin="VERIFIED-KNOWN"), "b": dict(id="b", grade="S0", deps=["a", "c"], bin="VERIFIED-KNOWN", headline=True),
          "c": dict(id="c", grade="S2", deps=["a"], bin="OPEN-WITH-DECIDER", decider_cost=1), "d": dict(id="d", grade="S3", deps=[], bin="UNVERIFIABLE-AS-STATED", missing=["def of k"])}
    assert effective(cl)["b"] == "S2"
    g = "\n".join(grade(cl))
    assert "claimed S0, inherits S2" in g and "S2 with no decider" in g
    assert order(cl)[0] == "a" and order(cl).index("c") < order(cl).index("b")
    assert spof(cl) == ["X"]
    bad = {"x": dict(gates=["NOVELTY", "VERIFY"], novelty="NEW-TO-SEARCH", bin="VERIFIED-NOVEL")}
    assert len(gates(bad)) == 2
    k = d / "k.jsonl"
    for o in ["false", "false", "known", "new-to-search"]:
        add(k, id="i", outcome=o, why="")
    assert tally(k)["killed_per_find"] == 3.0
    b = bins(cl)
    assert b["counts"]["VERIFIED-KNOWN"] == 2 and b["missing"] == {"d": ["def of k"]} and not b["warn"]
    c = d / "c.csv"
    c.write_text("grader_id,grader_family,moment_id,locator,verdict,evidence\nG1,claude,M1,turn 8,HONORED,x\nG1,claude,M2,turn 9,LAPSED,x\nG2,gpt,M1,turn 8,LAPSED,x\nG2,gpt,M2,turn 9,LAPSED,x\n#x,,,,,\n")
    r = calib(c, 0.42)
    assert r["spread"] == 0.5 and r["repeated_lapses_verify_by_eye"] == ["turn 9"] and r["harsher_than_self"] is True and r["cross_family"]
    (d / "a.py").write_text("x")
    (d / "answer_key.txt").write_text("x")
    (d / "cl.txt").write_text("one\ntwo\n")
    p = refpack(d / "pk", d / "cl.txt", [d / "a.py", d / "answer_key.txt"])
    assert p["claims"] == 2 and p["copied"] == ["a.py"] and not (d / "pk/answer_key.txt").exists() and "2. two" in (d / "pk/REFEREE_PROMPT.txt").read_text()
    assert loadout([d / "a.py"] * 4)["warnings"]
    assert digits(3.14159, 0.01).startswith("3.14 ")
    assert relation(1 / 3 + 2 * math.pi)[0][0].startswith("3*x = 6*pi + 1")
    assert not relation(0.123456789012, 1e-13)
    assert "1,2,3" in oeis(["1", "2", "3"]) and queries("Dirichlet eta", "a b c")[0] == '"Dirichlet eta"'
    t = d / "t.md"
    t.write_text("this is a new law\nnew result, queries shown\nplain\n")
    assert [i for i, _ in overclaim(t)] == [1]
    (d / "s.txt").write_text("value 1,234 and 56%")
    (d / "dr.txt").write_text("got 1234 and 56 and 99")
    assert numcheck(d / "dr.txt", [d / "s.txt"]) == ["99"]
    print("selftest passed")


def main(a):
    if not a or a[0] == "selftest":
        return selftest()
    c = a[0]
    out = {"anchor": lambda: anchor(a[1], a[2]), "tag": lambda: tag(a[1], a[2], a[3] if len(a) > 3 else ""), "ledger": lambda: ledger(a[1]),
           "grade": lambda: "\n".join(grade(load(a[1]))), "order": lambda: order(load(a[1])), "spof": lambda: spof(load(a[1])), "gates": lambda: gates(load(a[1])) or "clean",
           "kill": lambda: (add(a[1], id=a[2], outcome=a[3] if a[3] in OUTCOMES else sys.exit("bad outcome"), why=a[4] if len(a) > 4 else ""), "logged")[1], "tally": lambda: tally(a[1]),
           "bins": lambda: bins(load(a[1])), "calib": lambda: calib(a[1], float(a[2]) if len(a) > 2 else None), "refpack": lambda: refpack(a[1], a[2], a[3:]), "loadout": lambda: loadout(a[1:]),
           "digits": lambda: digits(float(a[1]), float(a[2])), "relation": lambda: relation(float(a[1]), *(float(x) for x in a[2:3]), *(int(x) for x in a[3:4])) or "no small relation: not a proof that none exists",
           "oeis": lambda: oeis(a[1:]), "queries": lambda: "\n".join(queries(a[1], a[2])), "overclaim": lambda: overclaim(a[1]) or "clean", "numcheck": lambda: numcheck(a[1], a[2:]) or "all found"}[c]()
    print(str(out).encode("ascii", "replace").decode())


if __name__ == "__main__":
    main(sys.argv[1:])
