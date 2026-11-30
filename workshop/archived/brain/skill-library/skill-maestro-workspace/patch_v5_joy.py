"""Maestro v5, the free pass (argv[1] = maestro.py):
- PURPOSE: the sheet says how the task serves the project's first open phase (or that it does not, and asks why now)
- reflect: what proved useful, the keyword traps learned, the wallflowers (pooled often, never chosen), the duets
- learned duets: skills rated useful in the same run become network edges (capped weight), so the map grows from use
- SCORE rows keep their pool's names (the raw material of reflect)"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


# learned duets: edges from co-rated useful skills, read from the ledger
rep('''    def network(self, seeds: list[tuple[str, float]], steps: int = 20) -> list[str]:''', '''    duets: dict[str, set[str]] = {}

    def network(self, seeds: list[tuple[str, float]], steps: int = 20) -> list[str]:''')
rep('''        adj = self.graph()
        tot = sum(s for _, s in seeds) or 1.0''', '''        adj = {k: set(v) for k, v in self.graph().items()}
        for a, bs in self.duets.items():                 # learned from use: rated useful together in one run
            if a in adj:
                adj[a] |= {b for b in bs if b in adj}
        tot = sum(s for _, s in seeds) or 1.0''')

rep('''def stay_inside(task: str) -> list[str]:''', '''def learned_duets(rows: list[dict]) -> dict[str, set[str]]:
    """Two skills rated useful in the same run are a duet; duets join the network as edges."""
    by_run: dict[str, set[str]] = {}
    for r in rows:
        if r.get("kind") == "RATE" and r.get("rating") == "useful":
            by_run.setdefault(r["run"], set()).add(r["skill"])
    out: dict[str, set[str]] = {}
    for names in by_run.values():
        for a in names:
            out.setdefault(a, set()).update(names - {a})
    return out


def purpose(ctx: list[str]) -> str | None:
    """Motivation as focus: tie the task to the first open phase, or say plainly that it does not advance it."""
    open_line = next((c for c in ctx if c.startswith("first phase still open:")), None)
    if not open_line:
        return None
    phase = open_line.split(":", 1)[1].strip().split(" (")[0]
    num = phase.split()[0] if phase else "?"
    serving = [c for c in ctx if c.startswith("plan card ") and f"(phase {num})" in c]
    if serving:
        return f"PURPOSE: this serves phase {phase} through {serving[0][10:16].strip()}; that is the work that moves the project."
    return (f"PURPOSE: the first open phase is {phase}; this task does not touch its cards. Say in one line why it is "
            "worth doing now, or turn to that phase.")


def reflect(rows: list[dict], top: int = 8) -> list[str]:
    """The Maestro looks back: proved useful, traps learned (wrong with reasons), wallflowers (pooled often, chosen
    never: the curiosity queue), duets."""
    from collections import Counter
    useful = Counter(r["skill"] for r in rows if r.get("kind") == "RATE" and r.get("rating") == "useful")
    wrong = [(r["skill"], r.get("why", "")) for r in rows if r.get("kind") == "RATE" and r.get("rating") == "wrong"]
    pooled = Counter(n for r in rows if r.get("kind") == "SCORE" for n in r.get("pool_names", []))
    chosen = {n for r in rows if r.get("kind") == "SCORE" for n in r.get("chosen", [])}
    wall = [(n, c) for n, c in pooled.most_common() if n not in chosen and c >= 2][:top]
    L = [f"REFLECT over {sum(1 for r in rows if r.get('kind') == 'SCORE')} runs, "
         f"{sum(1 for r in rows if r.get('kind') == 'RATE')} ratings, {sum(1 for r in rows if r.get('kind') == 'READ')} reads"]
    L.append("proved useful: " + (", ".join(f"{n} x{c}" for n, c in useful.most_common(top)) or "nothing rated useful yet"))
    L.append("traps learned (antibodies): " + ("; ".join(f"{n} ({w[:60]})" if w else n for n, w in wrong) or "none yet"))
    L.append("wallflowers (in the pool again and again, never chosen; try one): "
             + (", ".join(f"{n} x{c}" for n, c in wall) or "none yet (pools are recorded from v5 on)"))
    d = learned_duets(rows)
    pairs = sorted({tuple(sorted((a, b))) for a, bs in d.items() for b in bs})
    L.append("duets learned (rated useful together; now network edges): " + (", ".join(f"{a}+{b}" for a, b in pairs[:top]) or "none yet"))
    return L


def stay_inside(task: str) -> list[str]:''')

rep('''    st.append({"kind": "SCORE", "dials": DIAL_SHA,''', '''    st.append({"kind": "SCORE", "dials": DIAL_SHA, "pool_names": [c["name"] for c in pool[:POOL]],''')
rep('''            "context": plan_ctx, "agenda": phased, "debt": debt,''', '''            "context": plan_ctx, "agenda": phased, "debt": debt, "purpose": purpose(plan_ctx),''')
rep('''    if sheet.get("plain_adds"):''', '''    if sheet.get("purpose"):
        L.append(sheet["purpose"])
    if sheet.get("plain_adds"):''')
rep('''    lib.cache_dir = st.d''', '''    lib.cache_dir = st.d
    lib.duets = learned_duets(st.rows())''')
rep('''    elif cmd == "selfcheck":''', '''    elif cmd == "reflect":
        print("\\n".join(reflect(st.rows())))
    elif cmd == "selfcheck":''')
rep('''    python maestro.py selfcheck                                 # the reviewer skills as one skill-compose pipeline''',
    '''    python maestro.py selfcheck                                 # the reviewer skills as one skill-compose pipeline
    python maestro.py reflect                                   # useful, traps, wallflowers, duets: the Maestro looks back''')
# selftest
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    led = [{"kind": "RATE", "run": "r1", "skill": "a", "rating": "useful"},
           {"kind": "RATE", "run": "r1", "skill": "b", "rating": "useful"},
           {"kind": "RATE", "run": "r2", "skill": "c", "rating": "wrong", "why": "trap"},
           {"kind": "SCORE", "run": "r1", "chosen": ["a"], "pool_names": ["a", "w", "x"]},
           {"kind": "SCORE", "run": "r2", "chosen": ["c"], "pool_names": ["c", "w"]}]
    ok.append(learned_duets(led) == {"a": {"b"}, "b": {"a"}})
    rf = "\\n".join(reflect(led))
    ok.append("w x2" in rf and "c (trap)" in rf and "a+b" in rf)
    ok.append(purpose(["first phase still open: 3 Honest testing (OPEN: x)", "plan card GT175 (phase 3): y"]).startswith(
        "PURPOSE: this serves phase 3") and "does not touch" in purpose(["first phase still open: 3 Honest testing (OPEN)"]))
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v5 patched")
