"""v8h (argv[1] = maestro.py), crafting pass 1: the protocol as checkable state. `plan RUN SKILL --on SUBJECT "what
it should find"` records a pick's use-plan line; `baton RUN` prints the run's place in the Conductor's Protocol
(subject, questions, candidates, taste, commit, use, verdict, learn) with both pause points, and names the next
move. The picks are the skills given a use-plan line (the commit), else the sheet's chosen."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    python maestro.py close <run_id> "why"                      # a run never used for work: leaves the audit debt, counts for nothing
''', '''    python maestro.py close <run_id> "why"                      # a run never used for work: leaves the audit debt, counts for nothing
    python maestro.py plan <run_id> <skill> --on SUBJECT "what it should find"   # the pick's use-plan line (protocol step 4)
    python maestro.py baton <run_id>                            # where the run stands in the protocol, and the next move
''')
rep('''def stay_inside(task: str) -> list[str]:''', '''def baton(rows: list[dict], run: str) -> list[str]:
    """The Conductor's Protocol as state: each step met or not, the two pause points, and the next move."""
    s = next((r for r in rows if r.get("kind") == "SCORE" and r.get("run") == run), None)
    if s is None:
        return [f"BATON: no run {run}"]
    mine = [r for r in rows if r.get("run") == run]
    plans = {r["skill"]: r for r in mine if r.get("kind") == "USE_PLAN"}
    picks = list(plans) or list(s.get("chosen", []))
    tried = {r["skill"] for r in mine if r.get("kind") == "TRY"}
    tasted = {r["skill"] for r in mine if r.get("kind") == "TRY" and r.get("taste")}
    read = {r["skill"] for r in mine if r.get("kind") == "READ"}
    fits = {}
    for r in mine:
        if r.get("kind") == "FIT":
            fits[r["skill"]] = r["verdict"]
    rated = {sk for (_, sk) in rated_pairs(mine)}
    subject = next((pl.get("on") for pl in plans.values() if pl.get("on")), None) or \\
        next((r.get("subject") for r in mine if r.get("subject")), None)
    steps = [
        ("0 SUBJECT", bool(subject), f"named: {subject}" if subject else "name the exact subject (`plan ... --on FILE`)"),
        ("1 QUESTIONS", bool(s.get("questions")), "/".join(s.get("questions") or []) or "re-score with --questions"),
        ("2 CANDIDATES", bool(s.get("chosen")), f"{len(s.get('chosen', []))} on the sheet, menus {sorted(s.get('menus', {}))}"),
        ("3 TASTE", bool(tasted), f"{len(tasted)} tasted (optional; UNCALIBRATED)"),
        ("4 COMMIT", bool(plans) and 1 <= len(plans) <= 6,
         f"{len(plans)} picks with a use-plan line" if plans else "write a use-plan line per pick (`plan`)"),
        ("5 USE", bool(picks) and all(n in read and n in tried for n in picks),
         f"read {len(read & set(picks))}/{len(picks)}, run on the subject {len(tried & set(picks))}/{len(picks)}"),
        ("6 VERDICT", bool(picks) and all(n in fits for n in picks),
         f"{sum(n in fits for n in picks)}/{len(picks)} with works|misfit"),
        ("7 LEARN", bool(picks) and any(n in rated for n in picks), f"{len(rated & set(picks))}/{len(picks)} rated"),
    ]
    L = [f"BATON for run {run}" + (" (CLOSED)" if any(r.get("kind") == "CLOSE" for r in mine) else "")]
    for name, met, note in steps:
        L.append(f"  [{'x' if met else ' '}] {name:<13} {note}")
    p1 = bool(subject) and bool(plans) and all(n in tried for n in plans)
    p2 = bool(picks) and all(n in fits for n in picks)
    L.append(f"  PAUSE 1 (before using): {'clear' if p1 else 'NOT clear: subject named, a use-plan line and a run on the subject for every pick'}")
    L.append(f"  PAUSE 2 (before reporting): {'clear' if p2 else 'NOT clear: every pick needs works|misfit'}; then sweep the "
             "person's own words (open-steps-sweep) before saying done")
    nxt = next((name for name, met, _ in steps if not met and not name.startswith("3")), None)
    L.append(f"NEXT: {nxt}" if nxt else "NEXT: report, with each finding beside the pick and subject that produced it")
    return L


def stay_inside(task: str) -> list[str]:''')
rep('''    if cmd in ("read", "try", "fit", "taste", "close") and len(pos) > 1 and not any(''',
    '''    if cmd in ("read", "try", "fit", "taste", "close", "plan", "baton") and len(pos) > 1 and not any(''')
rep('''    elif cmd == "close" and len(pos) > 2:''', '''    elif cmd == "plan" and len(pos) > 3 and _opt(argv, "--on"):
        st.append({"kind": "USE_PLAN", "run": pos[1], "skill": pos[2], "on": _opt(argv, "--on"),
                   "expect": " ".join(pos[3:])[:300], "t": int(time.time())})
        print(f"USE_PLAN {pos[2]} on {_opt(argv, '--on')}: {' '.join(pos[3:])[:120]}")
    elif cmd == "baton" and len(pos) > 1:
        print("\\n".join(baton(st.rows(), pos[1])))
    elif cmd == "close" and len(pos) > 2:''')
rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question",
          "--questions")''', '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question",
          "--questions", "--on")''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    br = [{"kind": "SCORE", "run": "b", "chosen": ["k", "j"], "questions": ["ORDER"], "menus": {"A": ["k"]}},
          {"kind": "USE_PLAN", "run": "b", "skill": "k", "on": "plan.md", "expect": "keystones"}]
    b0 = "\\n".join(baton(br, "b"))
    br += [{"kind": "READ", "run": "b", "skill": "k"}, {"kind": "TRY", "run": "b", "skill": "k"},
           {"kind": "FIT", "run": "b", "skill": "k", "verdict": "works", "why": "x"},
           {"kind": "RATE", "run": "b", "skill": "k", "rating": "useful"}]
    b1 = "\\n".join(baton(br, "b"))
    ok.append("PAUSE 1 (before using): NOT clear" in b0 and "NEXT: 5 USE" in b0 and "PAUSE 1 (before using): clear" in b1
              and "PAUSE 2 (before reporting): clear" in b1 and "NEXT: report" in b1)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8h patched")
