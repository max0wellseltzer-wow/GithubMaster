"""v6 (argv[1] = maestro.py): Max's metrics and menus.

Max (2026-10-18): rate picks on "your fascinatinon, your enjoyment, your fun, your feelings, your love, your curiosity,
your motivation, your creativity, your full abilites, ON TOPIC generation, On topic research, relivent task doing,
relivent research, your relivent understandings and conceptions" and "maybe you should offer multiple based on diffrent
Ideas". So: every score sheet offers MENUS (A FIT, B CURIOSITY, C CREATIVE, D RESEARCH, E LOVED: distinct skills, one
idea each); `rate RUN <skill|menu:X> --by max|claude metric=0..5 ...` records METRIC rows; `metrics` prints the board
with a calibration line (Claude's self-ratings against Max's). Only Max's topic ratings become evidence (book or
antibody); Claude's ratings of itself are self-reports, S3, never evidence."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


# --- docstring --------------------------------------------------------------------------------------------------
rep('''    python maestro.py rate <run_id> <skill> useful|fascinating|favourite|unused|wrong
''', '''    python maestro.py rate <run_id> <skill> useful|fascinating|favourite|unused|wrong
    python maestro.py rate <run_id> <skill|menu:A..E> --by max|claude inner=4 topic=5 curiosity=3 ... [why]
    python maestro.py metrics                                   # Max's metrics board, menus by idea, calibration
''')

# --- constants and helpers ----------------------------------------------------------------------------------------
rep('''RRF_K = 60             # reciprocal rank fusion constant (Cormack et al. 2009)''',
    '''# Max's metrics (2026-10-18), 0-5. INNER are Claude's experience of the work: only Claude can report them, so they
# are self-reports (S3) and never evidence. TOPIC are about the work and checkable: Max's TOPIC ratings feed memory.
METRICS_INNER = ("fascination", "enjoyment", "fun", "feelings", "love", "curiosity", "motivation", "creativity",
                 "abilities")
METRICS_TOPIC = ("generation", "research", "task", "relevant_research", "understanding")
METRIC_ALIAS = {"fascinating": "fascination", "enjoy": "enjoyment", "feeling": "feelings", "full_abilities": "abilities",
                "on_topic_generation": "generation", "gen": "generation", "on_topic_research": "research",
                "relevant_task_doing": "task", "task_doing": "task", "relresearch": "relevant_research",
                "understandings": "understanding", "conceptions": "understanding", "concepts": "understanding"}
MENU_IDEAS = (("A", "FIT", "the conductor's pick: best fit under the no-corner-cutting rule"),
              ("B", "CURIOSITY", "never chosen in any run; taxed: one extra check before trusting it"),
              ("C", "CREATIVE", "one skill per family not in A, builders first: the widest mix"),
              ("D", "RESEARCH", "two readers and a checker: understand the task, then try to break the answer"),
              ("E", "LOVED", "Max's best-rated skills (his topic metrics) that are in this pool"))
RRF_K = 60             # reciprocal rank fusion constant (Cormack et al. 2009)''')

rep('''def diff_registry(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:''',
    '''def parse_metrics(tokens: list[str]) -> tuple[dict[str, float], list[str]]:
    """`key=value` words (0-5) -> scores; `inner=`/`topic=`/`all=` fill a group, a named metric overrides its group.
    Other words are the reason. Unknown keys and values outside 0-5 raise ValueError (nothing is guessed)."""
    group: dict[str, float] = {}
    named: dict[str, float] = {}
    why: list[str] = []
    for tok in tokens:
        if "=" not in tok:
            why.append(tok)
            continue
        k, v = tok.split("=", 1)
        k = METRIC_ALIAS.get(k.lower().replace("-", "_"), k.lower().replace("-", "_"))
        try:
            x = float(v)
        except ValueError:
            raise ValueError(f"METRIC_VALUE {tok}: a number 0-5") from None
        if not 0 <= x <= 5:
            raise ValueError(f"METRIC_RANGE {tok}: 0-5")
        if k in ("inner", "all"):
            group.update({m: x for m in METRICS_INNER})
        if k in ("topic", "all"):
            group.update({m: x for m in METRICS_TOPIC})
        if k in METRICS_INNER or k in METRICS_TOPIC:
            named[k] = x
        elif k not in ("inner", "topic", "all"):
            raise ValueError(f"METRIC_UNKNOWN {k}: one of {', '.join(METRICS_INNER + METRICS_TOPIC)}, inner, topic, all")
    if not group and not named:
        raise ValueError("METRIC_NONE: give at least one key=value")
    return {**group, **named}, why


def group_mean(scores: dict[str, float], names: tuple[str, ...]) -> float | None:
    xs = [scores[m] for m in names if m in scores]
    return round(sum(xs) / len(xs), 2) if xs else None


def latest_metrics(rows: list[dict]) -> list[dict]:
    """One METRIC row per (run, target, by): the latest (a re-rating replaces, the ledger keeps both)."""
    last: dict[tuple, dict] = {}
    for r in rows:
        if r.get("kind") == "METRIC":
            last[(r["run"], r["target"], r["by"])] = r
    return list(last.values())


def rated_pairs(rows: list[dict]) -> set[tuple[str, str]]:
    """(run, skill) pairs that carry a rating: RATE rows, METRIC rows on a skill, METRIC rows on a menu (its skills)."""
    menus = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
    out = {(r.get("run"), r.get("skill")) for r in rows if r.get("kind") == "RATE"}
    for r in rows:
        if r.get("kind") == "METRIC":
            tg = r["target"]
            members = menus.get(r["run"], {}).get(tg[5:], []) if tg.startswith("menu:") else [tg]
            out |= {(r["run"], m) for m in members}
    return out


def menus(weighed: list[dict], chosen: list[dict], rows: list[dict], desc: dict, family, k: int = 3) -> dict[str, list[str]]:
    """Several answers from one pool, one idea each, no skill in two menus (so Max compares ideas, not repeats)."""
    taken: set[str] = set()

    def take(names: list[str]) -> list[str]:
        picked: list[str] = []
        for n in names:
            if n not in taken and n not in picked:
                picked.append(n)
            if len(picked) == k:
                break
        taken.update(picked)
        return picked

    by_fit = [w["name"] for w in sorted(weighed, key=lambda r: (-r["fit"], r["name"]))]
    out = {"A": take([c["name"] for c in chosen])}
    ever = {n for r in rows if r.get("kind") == "SCORE" for n in r.get("chosen", [])}
    out["B"] = take([n for n in by_fit if n not in ever])
    fam_a = {family(n) for n in out["A"]}
    seen: set[str] = set()
    mix: list[str] = []
    for n in [n for n in by_fit if "BUILD" in roles_of(n, desc.get(n, ""))] + by_fit:
        f = family(n)
        if n in taken or f in fam_a or f in seen:
            continue
        seen.add(f)
        mix.append(n)
    out["C"] = take(mix)
    readers = [n for n in by_fit if n not in taken and "UNDERSTAND" in roles_of(n, desc.get(n, ""))][:k - 1]
    checks = [n for n in by_fit if n not in taken and n not in readers and is_checker(n, desc.get(n, ""))][:1]
    out["D"] = take(readers + checks + by_fit)
    loved: dict[str, list[float]] = {}
    menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
    for r in latest_metrics(rows):
        if r["by"] != "max":
            continue
        tm = group_mean(r["scores"], METRICS_TOPIC)
        if tm is None:
            continue
        tg = r["target"]
        for m in (menus_of.get(r["run"], {}).get(tg[5:], []) if tg.startswith("menu:") else [tg]):
            loved.setdefault(m, []).append(tm)
    best = sorted((n for n in by_fit if n in loved and sum(loved[n]) / len(loved[n]) >= 3),
                  key=lambda n: (-sum(loved[n]) / len(loved[n]), n))
    out["E"] = take(best)
    return out


def board(rows: list[dict]) -> list[str]:
    """Max's metrics board: each menu idea by Max and by Claude, the best skills by Max's topic ratings, and the
    calibration line (Claude's self-ratings against Max's on the same targets)."""
    M = latest_metrics(rows)
    if not M:
        return ["METRICS: none yet. After a run: `maestro.py rate RUN <skill|menu:A..E> --by max|claude inner=4 topic=5 ...`"]
    L = [f"METRICS over {len(M)} ratings (0-5). inner = {', '.join(METRICS_INNER)} (self-report when by Claude); "
         f"topic = {', '.join(METRICS_TOPIC)}"]
    L.append("menu idea       by Max: inner topic (n)    by Claude: inner topic (n)")
    for letter, name, _ in MENU_IDEAS:
        cells = []
        for who in ("max", "claude"):
            rs = [r for r in M if r["by"] == who and r["target"] == f"menu:{letter}"]
            im = [x for x in (group_mean(r["scores"], METRICS_INNER) for r in rs) if x is not None]
            tm = [x for x in (group_mean(r["scores"], METRICS_TOPIC) for r in rs) if x is not None]
            f = lambda xs: f"{sum(xs) / len(xs):.1f}" if xs else " -"  # noqa: E731
            cells.append(f"{f(im):>5} {f(tm):>5} ({len(rs)})")
        L.append(f"  {letter} {name:<11}  {cells[0]:<22}    {cells[1]}")
    sk: dict[str, list[float]] = {}
    for r in M:
        tm = group_mean(r["scores"], METRICS_TOPIC)
        if r["by"] == "max" and tm is not None and not r["target"].startswith("menu:"):
            sk.setdefault(r["target"], []).append(tm)
    if sk:
        L.append("skills Max rated on topic: " + ", ".join(f"{n} {sum(v) / len(v):.1f} (n{len(v)})" for n, v in
                                                          sorted(sk.items(), key=lambda x: -sum(x[1]) / len(x[1]))[:10]))
    L += calibration(M)
    return L


def calibration(M: list[dict]) -> list[str]:
    both: dict[tuple, dict] = {}
    for r in M:
        both.setdefault((r["run"], r["target"]), {})[r["by"]] = r["scores"]
    pairs = [v for v in both.values() if "max" in v and "claude" in v]
    if not pairs:
        return ["CALIBRATION: nothing rated by both Max and Claude yet; Claude's numbers are unchecked self-reports (S3)"]
    out = []
    for gname, names in (("inner", METRICS_INNER), ("topic", METRICS_TOPIC)):
        d = [group_mean(p["claude"], names) - group_mean(p["max"], names) for p in pairs
             if group_mean(p["claude"], names) is not None and group_mean(p["max"], names) is not None]
        if not d:
            continue
        mean = sum(d) / len(d)
        if len(d) >= 3 and mean > 1.0:
            out.append(f"SELF_INFLATION ({gname}): Claude rates {mean:+.1f} above Max over {len(d)} shared targets; "
                       "trust Max's numbers")
        else:
            out.append(f"CALIBRATION ({gname}): Claude minus Max {mean:+.1f} over {len(d)} shared target(s)"
                       + ("" if len(d) >= 3 else "; too few to judge"))
    return out


def diff_registry(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:''')

# --- Max's topic ratings become memory; Claude's never do ---------------------------------------------------------
rep('''        words = {r["run"]: set(r["words"]) for r in self.rows() if r.get("kind") == "SCORE" and r.get("words")}
        return [(words[r["run"]], r["skill"], r["rating"]) for r in self.rows()
                if r.get("kind") == "RATE" and r.get("run") in words]''',
    '''        rows = self.rows()
        words = {r["run"]: set(r["words"]) for r in rows if r.get("kind") == "SCORE" and r.get("words")}
        out = [(words[r["run"]], r["skill"], r["rating"]) for r in rows if r.get("kind") == "RATE" and r.get("run") in words]
        menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
        for r in latest_metrics(rows):              # Max's topic metrics only: Claude cannot grade its own homework
            tm = group_mean(r["scores"], METRICS_TOPIC)
            if r["by"] != "max" or tm is None or r["run"] not in words:
                continue
            tg = r["target"]
            if tg.startswith("menu:"):              # a good menu vouches for its members; a bad one blames none
                out += [(words[r["run"]], m, "useful") for m in menus_of.get(r["run"], {}).get(tg[5:], []) if tm >= 4]
            elif tm >= 4 or tm <= 1:
                out.append((words[r["run"]], tg, "useful" if tm >= 4 else "wrong"))
        return out''')

# --- score: menus in the sheet and the ledger ---------------------------------------------------------------------
rep('''    rated = {(r.get("run"), r.get("skill")) for r in st.rows() if r.get("kind") == "RATE"}
    debt = ''', '''    rated = rated_pairs(st.rows())
    offered = menus(weigh(pool, st.stats(), st.favourites()), chosen, st.rows(), lib.desc, lib.family)
    debt = ''')
rep('''               "agenda": [[ph, name] for ph, name, _ in phased],''',
    '''               "agenda": [[ph, name] for ph, name, _ in phased], "menus": offered,''')
rep('''            "context": plan_ctx, "agenda": phased, "debt": debt, "purpose": purpose(plan_ctx),''',
    '''            "context": plan_ctx, "agenda": phased, "debt": debt, "purpose": purpose(plan_ctx), "menus": offered,''')

# --- render -------------------------------------------------------------------------------------------------------
rep('''    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    plan = sheet.get("reading") or {}''', '''    if sheet.get("menus"):
        L.append(f"MENUS (one idea each, no skill twice; rate any: `maestro.py rate {sheet['run']} menu:B --by max "
                 "topic=4 inner=5`):")
        for letter, name, idea in MENU_IDEAS:
            got = sheet["menus"].get(letter, [])
            L.append(f"  {letter} {name:<10} " + (", ".join(got) if got else "(empty)") + f"   [{idea}]")
    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    plan = sheet.get("reading") or {}''')
rep('''f"on the task; afterwards `maestro.py rate {sheet['run']} {c['name']} useful|fascinating|favourite|unused|wrong`")''',
    '''f"on the task; afterwards `maestro.py rate {sheet['run']} {c['name']} useful|fascinating|favourite|unused|wrong` "
                 f"or with Max's metrics `maestro.py rate {sheet['run']} {c['name']} --by claude inner=4 topic=5 ...`")''')

# --- encore counts metric ratings ---------------------------------------------------------------------------------
rep('''    rated = {r["skill"]: r["rating"] for r in rows if r.get("kind") == "RATE" and r.get("run") == s["run"]}''',
    '''    rated = {r["skill"]: r["rating"] for r in rows if r.get("kind") == "RATE" and r.get("run") == s["run"]}
    for run_, sk in rated_pairs(rows):
        if run_ == s["run"]:
            rated.setdefault(sk, "metrics")''')

# --- CLI ----------------------------------------------------------------------------------------------------------
rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget")''',
    '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by")''')
rep('''    elif cmd == "rate" and len(pos) > 3 and pos[3] in RATINGS:''', '''    elif cmd == "rate" and len(pos) > 3 and any("=" in a for a in pos[3:]):
        by = _opt(argv, "--by")
        if by not in ("max", "claude"):
            print("RATE_REFUSED: say who rates: --by max or --by claude (a metric is never attributed silently)")
            return 2
        try:
            scores, why = parse_metrics(pos[3:])
        except ValueError as exc:
            print(f"RATE_REFUSED {exc}")
            return 2
        rows = st.rows()
        run_row = next((r for r in rows if r.get("kind") == "SCORE" and r.get("run") == pos[1]), None)
        if run_row is None:
            print(f"RATE_REFUSED: no run {pos[1]}")
            return 3
        target = pos[2]
        if target.lower().startswith("menu:"):
            target = "menu:" + target[5:].upper()
            members = run_row.get("menus", {}).get(target[5:])
            if not members:
                print(f"RATE_REFUSED: run {pos[1]} has no {target} (menus are recorded from v6 on)")
                return 3
        else:
            members = [target]
        if by == "claude" and not any(r.get("kind") == "READ" and r.get("run") == pos[1] and r.get("skill") in members
                                      for r in rows):
            print(f"RATE_REFUSED: Claude rates only what it read in run {pos[1]}; `maestro.py read {pos[1]} "
                  f"{' '.join(members)}` first")
            return 3
        st.append({"kind": "METRIC", "run": pos[1], "target": target, "by": by, "scores": scores,
                   "why": " ".join(why)[:300], "t": int(time.time())})
        im, tm = group_mean(scores, METRICS_INNER), group_mean(scores, METRICS_TOPIC)
        print(f"METRIC {target} by {by}: inner {im if im is not None else '-'} topic {tm if tm is not None else '-'}"
              + ("  (self-report, S3: never evidence for the ranking)" if by == "claude" else
                 "  (Max's topic score feeds the opening book at >= 4, an antibody at <= 1)"))
    elif cmd == "metrics":
        print("\\n".join(board(st.rows())))
    elif cmd == "rate" and len(pos) > 3 and pos[3] in RATINGS:''')

# --- selftest -----------------------------------------------------------------------------------------------------
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    sc, why = parse_metrics(["inner=4", "curiosity=5", "topic=3", "loved", "it"])
    ok.append(sc["curiosity"] == 5 and sc["fun"] == 4 and sc["task"] == 3 and why == ["loved", "it"])
    bad = 0
    for toks in (["fun=6"], ["vibes=3"], ["fun=x"], ["just", "words"]):
        try:
            parse_metrics(toks)
        except ValueError:
            bad += 1
    ok.append(bad == 4)
    wm = weigh([{"name": n, "score": s} for n, s in (("f1", 10), ("f2", 9.8), ("b1", 9.5), ("r1", 9.0), ("x1", 8))],
               {}, set())
    dm = {"f1": "build the thing", "f2": "build more", "b1": "write a draft", "r1": "read and map it", "x1": "audit it"}
    mn = menus(wm, [{"name": "f1"}, {"name": "f2"}], [{"kind": "SCORE", "run": "o", "chosen": ["b1"]}], dm,
               {"f1": "F", "f2": "F", "b1": "B", "r1": "R", "x1": "X"}.get)
    flat = [n for v in mn.values() for n in v]
    ok.append(mn["A"] == ["f1", "f2"] and "b1" not in mn["B"] and len(flat) == len(set(flat)))
    mr = [{"kind": "SCORE", "run": "q", "words": ["w"], "chosen": ["a"], "menus": {"A": ["a", "b"]}},
          {"kind": "METRIC", "run": "q", "target": "menu:A", "by": "max", "scores": {"task": 5.0, "research": 4.0}},
          {"kind": "METRIC", "run": "q", "target": "c", "by": "claude", "scores": {"task": 5.0}},
          {"kind": "METRIC", "run": "q", "target": "d", "by": "max", "scores": {"task": 0.0}}]
    import tempfile as _tf
    with _tf.TemporaryDirectory() as td2:
        s2 = State(Path(td2))
        for r in mr:
            s2.append(r)
        mem = s2.memory()
    ok.append(({"w"}, "a", "useful") in mem and ({"w"}, "b", "useful") in mem and ({"w"}, "d", "wrong") in mem
              and not any(m[1] == "c" for m in mem))
    infl = [{"kind": "METRIC", "run": f"r{i}", "target": "s", "by": b, "scores": {"fun": v}}
            for i in range(3) for b, v in (("max", 2.0), ("claude", 5.0))]
    ok.append(any(x.startswith("SELF_INFLATION (inner)") for x in board(infl))
              and ("q", "b") in rated_pairs(mr))
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v6 patched")
