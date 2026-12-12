"""v7 (argv[1] = maestro.py): the FIT gate - does the chosen skill actually work on the task's subject?

Max (2026-10-18): "two of the first skills you picked didn't even work on what I told you to use the skills on";
"not one of them includes checking if the SKILL you select actually works on the task at hand". Run 67d8232c4d
picked cross-cutting-check (it reads append-only logs) for a plan, which is not one, and plan-closure, which was
never run. So: `try` runs a pick on the real subject and records what came out; `fit` records works|misfit, and
"works" needs a TRY of that skill in that run; a good rating (RATE useful/fascinating/favourite, or Claude's metrics)
needs FIT works; Claude's misfit is evidence (an antibody: Claude may mark its own pick wrong, never right on its own
word); encore closes a phase only when its skill has a FIT verdict; the sheet opens with the FIT CHECK."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    python maestro.py metrics                                   # Max's metrics board, menus by idea, calibration
''', '''    python maestro.py metrics                                   # Max's metrics board, menus by idea, calibration
    python maestro.py try <run_id> <skill> -- <its command on the real subject>   # FIT: run it on the task's subject
    python maestro.py fit <run_id> <skill> works|misfit "why"   # works needs a TRY; misfit is an antibody
''')

rep('''def diff_registry(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:''',
    '''def fit_of(rows: list[dict], run: str, skill: str) -> str | None:
    """The latest FIT verdict of a skill in a run: 'works', 'misfit' or None."""
    v = None
    for r in rows:
        if r.get("kind") == "FIT" and r.get("run") == run and r.get("skill") == skill:
            v = r["verdict"]
    return v


def diff_registry(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:''')

# stats and memory: a misfit is a 'wrong'
rep('''        rows = self.rows()
        menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
        for r in latest_metrics(rows):               # Max's topic metrics join the record (v6c, bench E13)''',
    '''        rows = self.rows()
        for r in rows:                               # a pick that did not work on its task's subject (v7 FIT gate)
            if r.get("kind") == "FIT" and r.get("verdict") == "misfit":
                s.setdefault(r["skill"], {}).setdefault("wrong", 0)
                s[r["skill"]]["wrong"] += 1
        menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
        for r in latest_metrics(rows):               # Max's topic metrics join the record (v6c, bench E13)''')
rep('''        out = [(words[r["run"]], r["skill"], r["rating"]) for r in rows if r.get("kind") == "RATE" and r.get("run") in words]''',
    '''        out = [(words[r["run"]], r["skill"], r["rating"]) for r in rows if r.get("kind") == "RATE" and r.get("run") in words]
        out += [(words[r["run"]], r["skill"], "wrong") for r in rows
                if r.get("kind") == "FIT" and r.get("verdict") == "misfit" and r.get("run") in words]''')

# encore: done needs read + rated + a FIT verdict
rep('''        elif name in read and name in rated:
            L.append(f"  {ph:<10} {name}: done ({rated[name]})")
        else:
            state = "read, not yet rated" if name in read else "not yet read"''',
    '''        elif name in read and name in rated and fit_of(rows, s["run"], name):
            L.append(f"  {ph:<10} {name}: done ({rated[name]}, FIT {fit_of(rows, s['run'], name)})")
        else:
            state = ("no FIT verdict yet (`maestro.py try` it on the subject, then `fit`)" if name in read and name in rated
                     else "read, not yet rated" if name in read else "not yet read")''')

# the sheet opens its work with the FIT CHECK
rep('''    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    plan = sheet.get("reading") or {}''', '''    L.append(f"FIT CHECK (first, before trusting any pick): name the task's exact subject (file, section, data), then run "
             f"each pick ON IT: `maestro.py try {sheet['run']} <skill> -- <its command on the subject>`, and record "
             f"`maestro.py fit {sheet['run']} <skill> works|misfit \\"why\\"`. A skill whose input is a different kind of "
             "thing (a log, a series, code) than the subject is a misfit: drop it and take the next pick.")
    for c in sheet["chosen"]:
        L.append(f"  {c['name']:<30} its command: {c.get('first_cmd') or '(none in SKILL.md: read its tool section)'}")
    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    plan = sheet.get("reading") or {}''')

# gates on good ratings
rep('''        if by == "claude" and not any(r.get("kind") == "READ" and r.get("run") == pos[1] and r.get("skill") in members
                                      for r in rows):''', '''        if by == "claude" and not all(fit_of(rows, pos[1], m) == "works" for m in members) and (
                group_mean(scores, METRICS_TOPIC) or 0) > 1:
            print(f"RATE_REFUSED: Claude rates a pick above 1 only after it WORKED on the task's subject in run "
                  f"{pos[1]}: `maestro.py try {pos[1]} <skill> -- <command>` then `fit ... works`")
            return 3
        if by == "claude" and not any(r.get("kind") == "READ" and r.get("run") == pos[1] and r.get("skill") in members
                                      for r in rows):''')
rep('''        if pos[3] in ("useful", "fascinating", "favourite") and not read:''',
    '''        if pos[3] in ("useful", "fascinating", "favourite") and fit_of(st.rows(), pos[1], pos[2]) != "works":
            print(f"RATE_REFUSED: {pos[2]} has no FIT works in run {pos[1]}; run it on the task's subject first "
                  f"(`maestro.py try {pos[1]} {pos[2]} -- <command>`, then `maestro.py fit {pos[1]} {pos[2]} works \\"why\\"`)")
            return 3
        if pos[3] in ("useful", "fascinating", "favourite") and not read:''')

# the try and fit commands
rep('''    elif cmd == "metrics":''', '''    elif cmd == "try" and len(pos) > 2 and "--" in argv:
        import subprocess
        run_cmd = argv[argv.index("--") + 1:]
        if not run_cmd:
            print("TRY_REFUSED: give the command after --")
            return 2
        exe = [sys.executable if run_cmd[0] in ("python", "py") else run_cmd[0], *run_cmd[1:]]
        try:
            r = subprocess.run(exe, capture_output=True, text=True, timeout=600)
            out, code = (r.stdout + r.stderr), r.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            out, code = f"{type(exc).__name__}: {exc}", -1
        lines = out.splitlines()
        st.append({"kind": "TRY", "run": pos[1], "skill": pos[2], "cmd": run_cmd, "exit": code, "lines": len(lines),
                   "head": out[:600], "t": int(time.time())})
        print("\\n".join(lines[:40]) + (f"\\n... ({len(lines) - 40} more lines)" if len(lines) > 40 else ""))
        print(f"TRY {pos[2]} exit {code}, {len(lines)} lines. Now judge it on the TASK, not the exit code: did it read "
              f"the subject as the kind of thing it is, and say something the task can use? `maestro.py fit {pos[1]} "
              f"{pos[2]} works|misfit \\"why\\"`")
    elif cmd == "fit" and len(pos) > 3 and pos[3] in ("works", "misfit"):
        rows = st.rows()
        if pos[3] == "works" and not any(r.get("kind") == "TRY" and r.get("run") == pos[1] and r.get("skill") == pos[2]
                                         for r in rows):
            print(f"FIT_REFUSED: 'works' needs a TRY of {pos[2]} on the subject in run {pos[1]} "
                  f"(`maestro.py try {pos[1]} {pos[2]} -- <command>`)")
            return 3
        if not pos[4:]:
            print("FIT_REFUSED: say why in words (what it found on the subject, or why the subject is the wrong kind)")
            return 2
        st.append({"kind": "FIT", "run": pos[1], "skill": pos[2], "verdict": pos[3], "why": " ".join(pos[4:])[:300],
                   "t": int(time.time())})
        print(f"FIT {pos[2]} {pos[3]}" + ("  (an antibody: similar tasks will not get it again)" if pos[3] == "misfit" else ""))
    elif cmd == "metrics":''')

# selftest
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    fr = [{"kind": "SCORE", "run": "f", "words": ["plan", "card"], "chosen": ["log-reader", "lens"]},
          {"kind": "FIT", "run": "f", "skill": "log-reader", "verdict": "misfit", "why": "reads append-only logs"},
          {"kind": "FIT", "run": "f", "skill": "lens", "verdict": "works", "why": "x"}]
    with _tf.TemporaryDirectory() as td4:
        s4 = State(Path(td4))
        for r in fr:
            s4.append(r)
        fm, fs = s4.memory(), s4.stats()
    ok.append(({"plan", "card"}, "log-reader", "wrong") in fm and fs["log-reader"].get("wrong") == 1
              and fit_of(fr, "f", "lens") == "works" and fit_of(fr, "f", "nope") is None)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v7 patched")
