"""v8f (argv[1] = maestro.py): the record per (skill, question) and a Thompson curiosity pick (PREREG Amendment 10).
`score --questions Q1,Q2` stores the task's questions in its SCORE row; `stats(questions)` counts ratings, FIT verdicts
and Max's topic metrics only from runs that share a question (the 'chosen' novelty count stays global); encore's
curiosity pick is a Beta(good+1, bad+1) draw per pool skill over the run's questions, seeded by the run id."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    def stats(self) -> dict[str, dict[str, int]]:
        s: dict[str, dict[str, int]] = {}
        for r in self.rows():
            if r.get("kind") == "SCORE":
                for n in r.get("chosen", []):
                    s.setdefault(n, {}).setdefault("chosen", 0)
                    s[n]["chosen"] += 1
            elif r.get("kind") == "RATE":''', '''    def stats(self, questions: list[str] | tuple = ()) -> dict[str, dict[str, int]]:
        """Each skill's record. With `questions`, verdicts count only from runs that asked one of them (v8f: a rating
        on a planning task no longer moves a forecasting task); the 'chosen' novelty count stays global."""
        s: dict[str, dict[str, int]] = {}
        allrows = self.rows()
        keep = None
        if questions:
            keep = {r["run"] for r in allrows if r.get("kind") == "SCORE" and set(r.get("questions") or ()) & set(questions)}
        for r in allrows:
            if keep is not None and r.get("kind") != "SCORE" and r.get("run") not in keep:
                continue
            if r.get("kind") == "SCORE":
                for n in r.get("chosen", []):
                    s.setdefault(n, {}).setdefault("chosen", 0)
                    s[n]["chosen"] += 1
            elif r.get("kind") == "RATE":''')
rep('''        rows = self.rows()
        for r in rows:                               # a pick that did not work on its task's subject (v7 FIT gate)''',
    '''        rows = [r for r in allrows if keep is None or r.get("kind") == "SCORE" or r.get("run") in keep]
        for r in rows:                               # a pick that did not work on its task's subject (v7 FIT gate)''')
rep('''def score(lib: Library, st: State, task: str, top: int = 6, graph: bool = False) -> dict:''',
    '''def score(lib: Library, st: State, task: str, top: int = 6, graph: bool = False, questions: tuple = ()) -> dict:''')
for old in ('''    chosen, notes = select(weigh(pool, st.stats(), st.favourites()), top, lib.family)''',
            '''        chk = next((c for c in weigh(pool, st.stats(), st.favourites())''',
            '''    weighed_all = {r["name"]: r for r in weigh(pool, st.stats(), st.favourites())}''',
            '''    phased = agenda(chosen, weigh(pool, st.stats(), st.favourites()), lib.desc)''',
            '''    offered = menus(weigh(pool, st.stats(), st.favourites()), chosen, st.rows(), lib.desc, lib.family)'''):
    rep(old, old.replace("st.stats()", "st.stats(questions)"))
rep('''               "agenda": [[ph, name] for ph, name, _ in phased], "menus": offered,''',
    '''               "agenda": [[ph, name] for ph, name, _ in phased], "menus": offered, "questions": list(questions),''')
rep('''    wall = [n for n in s.get("pool_names", []) if n not in chosen_ever and n not in on_agenda]
    if wall:
        L.append(f"CURIOSITY (one, taxed: one extra check before trusting it): {wall[0]} sat in this run's pool and has "
                 "never been chosen")''', '''    pick = thompson_pick(rows, s, exclude=on_agenda)
    if pick:
        L.append(f"CURIOSITY (one, taxed: one extra check before trusting it): {pick[0]} - Thompson draw {pick[1]:.2f} "
                 f"from its record on this run's questions ({pick[2]})")''')
rep('''def stay_inside(task: str) -> list[str]:''', '''def thompson_pick(rows: list[dict], s: dict, exclude: set = frozenset()) -> tuple[str, float, str] | None:
    """The curiosity pick: for each skill in the run's pool (not on its agenda), draw theta ~ Beta(good+1, bad+1) from
    its record on the run's questions (good = useful / FIT works / Max >= 4; bad = wrong, unused, misfit, Max <= 1) and
    take the highest draw. Untried skills draw from Beta(1, 1), known misfits from a low Beta: exploration with memory."""
    import random
    qs = tuple(s.get("questions") or ())
    rng = random.Random(s["run"])
    st = State.__new__(State)
    st.rows = lambda: rows                                   # reuse stats() over the given rows
    rec = State.stats(st, qs)
    works = {r["skill"] for r in rows if r.get("kind") == "FIT" and r.get("verdict") == "works"
             and (not qs or r.get("run") in {x["run"] for x in rows if x.get("kind") == "SCORE"
                                             and set(x.get("questions") or ()) & set(qs)})}
    best = None
    for n in s.get("pool_names", []):
        if n in exclude:
            continue
        r = rec.get(n, {})
        good = r.get("useful", 0) + r.get("favourite", 0) + (1 if n in works else 0)
        bad = r.get("wrong", 0) + r.get("unused", 0)
        theta = rng.betavariate(good + 1, bad + 1)
        if best is None or theta > best[1]:
            best = (n, theta, f"{good} good, {bad} bad" + (f" on {'/'.join(qs)}" if qs else " overall"))
    return best


def stay_inside(task: str) -> list[str]:''')
rep('''        sheet = score(lib, st, " ".join(pos[1:]), top, "--graph" in flags)''',
    '''        qs = tuple(q.strip().upper() for q in (_opt(argv, "--questions") or "").split(",") if q.strip())
        sheet = score(lib, st, " ".join(pos[1:]), top, "--graph" in flags, qs)''')
rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question")''',
    '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question",
          "--questions")''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    qr = [{"kind": "SCORE", "run": "p", "chosen": ["x"], "questions": ["FIND_GAPS"]},
          {"kind": "SCORE", "run": "f", "chosen": ["y"], "questions": ["FORECAST"]},
          {"kind": "RATE", "run": "p", "skill": "x", "rating": "useful"},
          {"kind": "RATE", "run": "f", "skill": "x", "rating": "wrong"}]
    with _tf.TemporaryDirectory() as td5:
        s5 = State(Path(td5))
        for r in qr:
            s5.append(r)
        g, fq = s5.stats(), s5.stats(("FIND_GAPS",))
    ok.append(g["x"].get("useful") == 1 and g["x"].get("wrong") == 1 and fq["x"].get("useful") == 1
              and "wrong" not in fq["x"] and fq["y"].get("chosen") == 1)
    tp = thompson_pick(qr + [{"kind": "FIT", "run": "p", "skill": "bad", "verdict": "misfit", "why": "w"}] * 9,
                       {"run": "z", "questions": ["FIND_GAPS"], "pool_names": ["bad", "fresh"]})
    ok.append(tp is not None and tp[0] == "fresh")
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8f patched")
