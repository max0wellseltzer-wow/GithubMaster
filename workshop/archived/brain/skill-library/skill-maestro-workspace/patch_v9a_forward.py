"""v9a (argv[1] = maestro.py): the running log of Max's ratings (PREREG Amendment 15).
SCORE rows store the task text, the code hash and skill-finder's own top 3 at decision time; `forward` scores Maestro
and the finder only on runs Max rated afterwards; `last` stands for the newest run id in read/rate/fit/try/plan/
baton/encore/close."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    python maestro.py baton <run_id>                            # where the run stands in the protocol, and the next move
''', '''    python maestro.py baton <run_id>                            # where the run stands in the protocol, and the next move
    python maestro.py forward [--write FILE]                    # the running log of Max's ratings: Maestro vs skill-finder, forward
    (any <run_id> may be written `last`: the newest score run)
''')
rep('''               "agenda": [[ph, name] for ph, name, _ in phased], "menus": offered, "questions": list(questions),''',
    '''               "agenda": [[ph, name] for ph, name, _ in phased], "menus": offered, "questions": list(questions),
               "task": task[:2000], "code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12],
               "finder_top": [r["name"] for r in lib.search(task, 3)],''')
rep('''def stay_inside(task: str) -> list[str]:''', '''def wilson_ci(k: int, n: int) -> str:
    import math
    if n == 0:
        return "[-]"
    z, ph = 1.96, k / n
    c = (ph + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f"[{max(0.0, c - h):.2f}, {min(1.0, c + h):.2f}]"


def forward(rows: list[dict]) -> list[str]:
    """The running log (PREREG Amendment 15): only runs Max rated; picks frozen at decision time."""
    import math
    scores = {r["run"]: r for r in rows if r.get("kind") == "SCORE"}
    appr: dict[str, set[str]] = {}
    rej: dict[str, set[str]] = {}
    for r in latest_metrics(rows):
        if r["by"] != "max" or r["run"] not in scores:
            continue
        tm = group_mean(r["scores"], METRICS_TOPIC)
        if tm is None:
            continue
        tg = r["target"]
        members = scores[r["run"]].get("menus", {}).get(tg[5:], []) if tg.startswith("menu:") else [tg]
        if tm >= 4:
            appr.setdefault(r["run"], set()).update(members)
        elif tm <= 1:
            rej.setdefault(r["run"], set()).update(members)
    rated = sorted(set(appr) | set(rej), key=lambda x: scores[x].get("t", 0))
    live = [x for x in rated if scores[x].get("finder_top") is not None]
    legacy = [x for x in rated if scores[x].get("finder_top") is None]
    L = [f"FORWARD LOG: {len(live)} rated run(s) with frozen picks, {len(legacy)} LEGACY (rated before v9a: no finder "
         f"baseline). Approved = Max topic >= 4 (or a menu he rated >= 4); rejected = <= 1."]
    m1 = m3 = f1 = f3 = 0
    b = c = 0
    wins = {k: 0 for k in "ABCDE"}
    rejected_in_a = 0
    by_code: dict[str, list[int]] = {}
    for x in live:
        s = scores[x]
        a = s.get("menus", {}).get("A", [])
        fz = s.get("finder_top", [])
        good = appr.get(x, set())
        mh1, mh3 = bool(a[:1] and a[0] in good), bool(good & set(a))
        fh1, fh3 = bool(fz[:1] and fz[0] in good), bool(good & set(fz))
        m1 += mh1
        m3 += mh3
        f1 += fh1
        f3 += fh3
        b += mh3 and not fh3
        c += fh3 and not mh3
        rejected_in_a += bool(rej.get(x, set()) & set(a))
        for k in wins:
            wins[k] += bool(good & set(s.get("menus", {}).get(k, [])))
        by_code.setdefault(s.get("code", "?"), [0, 0])
        by_code[s.get("code", "?")][0] += mh3
        by_code[s.get("code", "?")][1] += 1
        L.append(f"  {time.strftime('%m-%d %H:%M', time.gmtime(s.get('t', 0)))} {x} {s.get('code', '?')}  Maestro A "
                 f"{'@1' if mh1 else '  '}{'@3' if mh3 else '  '}  finder {'@1' if fh1 else '  '}{'@3' if fh3 else '  '}  "
                 f"approved {sorted(good)[:3]}  | {s.get('task', '')[:70]}")
    n = len(live)
    if n:
        L.append(f"Maestro@1 {m1}/{n} {wilson_ci(m1, n)}   Maestro@3 {m3}/{n} {wilson_ci(m3, n)}   "
                 f"finder@1 {f1}/{n} {wilson_ci(f1, n)}   finder@3 {f3}/{n} {wilson_ci(f3, n)}")
        L.append(f"menu A held a skill Max rejected in {rejected_in_a}/{n} run(s); menu wins "
                 + ", ".join(f"{k} {v}/{n}" for k, v in wins.items()))
        L.append("by code version (Maestro@3): " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in by_code.items()))
        if n >= 10:
            k_ = min(b, c)
            pm = min(1.0, 2 * sum(math.comb(b + c, i) for i in range(k_ + 1)) / 2 ** (b + c)) if b + c else 1.0
            L.append(f"McNemar Maestro@3 vs finder@3: Maestro-only {b}, finder-only {c}, exact p {pm:.3f}")
        else:
            L.append(f"(n {n} < 10: counts and intervals only; the McNemar test starts at 10 rated runs)")
    else:
        L.append("No rated run with frozen picks yet: after a run, Max rates it in chat and Claude records "
                 "`maestro.py rate last menu:A --by max topic=<0-5> \\"<his words>\\"`.")
    for x in legacy:
        L.append(f"  LEGACY {x}: approved {sorted(appr.get(x, set()))[:3]} rejected {sorted(rej.get(x, set()))[:3]}")
    return L


def stay_inside(task: str) -> list[str]:''')
rep('''    if cmd in ("read", "try", "fit", "taste", "close", "plan", "baton") and len(pos) > 1 and not any(''',
    '''    if len(pos) > 1 and pos[1] == "last" and cmd in ("read", "try", "fit", "taste", "close", "plan", "baton", "rate",
                                                      "encore"):
        runs = [r["run"] for r in st.rows() if r.get("kind") == "SCORE"]
        if not runs:
            print("RUN_UNKNOWN: no score run yet")
            return 3
        pos[1] = runs[-1]
        print(f"(last = run {pos[1]})")
    if cmd in ("read", "try", "fit", "taste", "close", "plan", "baton") and len(pos) > 1 and not any(''')
rep('''    elif cmd == "baton" and len(pos) > 1:''', '''    elif cmd == "forward":
        out = "\\n".join(forward(st.rows()))
        print(out)
        if _opt(argv, "--write"):
            Path(_opt(argv, "--write")).write_text(out + "\\n", encoding="utf-8")
    elif cmd == "baton" and len(pos) > 1:''')
rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question",
          "--questions", "--on")''', '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question",
          "--questions", "--on", "--write")''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    fw = [{"kind": "SCORE", "run": "r1", "t": 1, "code": "c1", "finder_top": ["f", "g", "h"], "task": "x",
           "menus": {"A": ["a", "b", "c"], "B": ["d"]}},
          {"kind": "SCORE", "run": "r2", "t": 2, "code": "c1", "finder_top": ["a", "q", "r"], "task": "y",
           "menus": {"A": ["s", "t", "u"]}},
          {"kind": "SCORE", "run": "old", "t": 0, "menus": {"A": ["z"]}},
          {"kind": "METRIC", "run": "r1", "target": "b", "by": "max", "scores": {"task": 5.0}},
          {"kind": "METRIC", "run": "r1", "target": "c", "by": "claude", "scores": {"task": 5.0}},
          {"kind": "METRIC", "run": "r2", "target": "menu:A", "by": "max", "scores": {"task": 1.0}},
          {"kind": "METRIC", "run": "old", "target": "z", "by": "max", "scores": {"task": 4.0}}]
    fo = "\\n".join(forward(fw))
    ok.append("2 rated run(s) with frozen picks, 1 LEGACY" in fo and "Maestro@1 0/2" in fo and "Maestro@3 1/2" in fo
              and "finder@3 0/2" in fo and "rejected in 1/2" in fo and "B 0/2" in fo)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v9a patched")
