"""v5c (argv[1] = maestro.py): `encore [RUN]` - the conductor across a session. SCORE rows keep their agenda; encore
reads the run (default: the latest), marks each phase done when its skill was read AND rated in that run, names the
next phase with its first command, offers one wallflower as the curiosity pick (excitement tax applies), and says
CLOSED when every phase is done."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    st.append({"kind": "SCORE", "dials": DIAL_SHA, "pool_names": [c["name"] for c in pool[:POOL]],''',
    '''    st.append({"kind": "SCORE", "dials": DIAL_SHA, "pool_names": [c["name"] for c in pool[:POOL]],
               "agenda": [[ph, name] for ph, name, _ in phased],
               "first_cmds": {c["name"]: c.get("first_cmd") for c in chosen},''')
rep('''def stay_inside(task: str) -> list[str]:''', '''def encore(rows: list[dict], run: str | None = None) -> list[str]:
    """The next move of a run: phases done (skill read and rated in the run), the next phase and its command, one
    wallflower as the curiosity pick, or CLOSED."""
    scores = [r for r in rows if r.get("kind") == "SCORE" and r.get("agenda")]
    if not scores:
        return ["ENCORE: no run with an agenda yet (runs record their agenda from v5 on)"]
    s = next((r for r in scores if r["run"] == run), None) if run else scores[-1]
    if s is None:
        return [f"ENCORE: run {run} not found"]
    read = {r["skill"] for r in rows if r.get("kind") == "READ" and r.get("run") == s["run"]}
    rated = {r["skill"]: r["rating"] for r in rows if r.get("kind") == "RATE" and r.get("run") == s["run"]}
    L = [f"ENCORE for run {s['run']}"]
    nxt = None
    for ph, name in s["agenda"]:
        if name == "-":
            L.append(f"  {ph:<10} -  (no skill served it; done by hand)")
        elif name in read and name in rated:
            L.append(f"  {ph:<10} {name}: done ({rated[name]})")
        else:
            state = "read, not yet rated" if name in read else "not yet read"
            L.append(f"  {ph:<10} {name}: {state}")
            nxt = nxt or (ph, name)
    if nxt is None:
        L.append("CLOSED: every phase was read and rated. Start the next task with `maestro.py score`.")
        return L
    cmd = (s.get("first_cmds") or {}).get(nxt[1])
    L.append(f"NEXT: {nxt[0]} with {nxt[1]}" + (f": run `{cmd}`" if cmd else ": open its SKILL.md") +
             f"; then `maestro.py read {s['run']} {nxt[1]}` and `maestro.py rate {s['run']} {nxt[1]} <rating>`")
    chosen_ever = {n for r in rows if r.get("kind") == "SCORE" for n in r.get("chosen", [])}
    wall = [n for n in s.get("pool_names", []) if n not in chosen_ever]
    if wall:
        L.append(f"CURIOSITY (one, taxed: one extra check before trusting it): {wall[0]} sat in this run's pool and has "
                 "never been chosen")
    return L


def stay_inside(task: str) -> list[str]:''')
rep('''    elif cmd == "reflect":''', '''    elif cmd == "encore":
        print("\\n".join(encore(st.rows(), pos[1] if len(pos) > 1 else None)))
    elif cmd == "reflect":''')
rep('''    python maestro.py reflect                                   # useful, traps, wallflowers, duets: the Maestro looks back''',
    '''    python maestro.py reflect                                   # useful, traps, wallflowers, duets: the Maestro looks back
    python maestro.py encore [RUN]                              # the next move of a run, phase by phase, until CLOSED''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    er = [{"kind": "SCORE", "run": "z", "chosen": ["u", "b"], "pool_names": ["u", "b", "shy"],
           "agenda": [["UNDERSTAND", "u"], ["BUILD", "b"]], "first_cmds": {"b": "python b.py go"}},
          {"kind": "READ", "run": "z", "skill": "u"}, {"kind": "RATE", "run": "z", "skill": "u", "rating": "useful"}]
    e1 = "\\n".join(encore(er))
    er += [{"kind": "READ", "run": "z", "skill": "b"}, {"kind": "RATE", "run": "z", "skill": "b", "rating": "unused"}]
    ok.append("NEXT: BUILD with b: run `python b.py go`" in e1 and "CURIOSITY" in e1 and "shy" in e1
              and "CLOSED" in "\\n".join(encore(er)))
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v5c patched")
