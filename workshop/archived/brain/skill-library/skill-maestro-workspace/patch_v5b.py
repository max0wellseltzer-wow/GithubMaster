"""v5b (argv[1] = maestro.py): PURPOSE aims at the first phase that WORK can move (OPEN), and lists the phases that
wait on Max (NEEDS_MAX) apart; found on the first real sheet, which aimed a GT175 task at phase 2 (Max's anchor)."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''            first_open = next((r for r in rows if r[1] in ("OPEN", "NEEDS_MAX")), None)
            out.append("project phases: " + "; ".join(f"{r[0].split()[0]} {r[1]}" for r in rows))
            if first_open:
                out.append(f"first phase still open: {first_open[0]} ({first_open[1]}: {first_open[2][:90]})")''',
    '''            first_open = next((r for r in rows if r[1] == "OPEN"), None)
            waiting = [r[0].split()[0] for r in rows if r[1] == "NEEDS_MAX"]
            out.append("project phases: " + "; ".join(f"{r[0].split()[0]} {r[1]}" for r in rows))
            if first_open:
                out.append(f"first phase work can move: {first_open[0]} ({first_open[2][:90]})")
            if waiting:
                out.append(f"phases waiting on Max: {', '.join(waiting)}")''')
rep('''    open_line = next((c for c in ctx if c.startswith("first phase still open:")), None)''',
    '''    open_line = next((c for c in ctx if c.startswith("first phase work can move:")), None)''')
rep('''    ok.append(purpose(["first phase still open: 3 Honest testing (OPEN: x)", "plan card GT175 (phase 3): y"]).startswith(
        "PURPOSE: this serves phase 3") and "does not touch" in purpose(["first phase still open: 3 Honest testing (OPEN)"]))''',
    '''    ok.append(purpose(["first phase work can move: 3 Honest testing (x)", "plan card GT175 (phase 3): y"]).startswith(
        "PURPOSE: this serves phase 3") and "does not touch" in purpose(["first phase work can move: 3 Honest testing (x)"]))''')
rep('''        return (f"PURPOSE: the first open phase is {phase}; this task does not touch its cards. Say in one line why it is "
            "worth doing now, or turn to that phase.")''',
    '''        return (f"PURPOSE: the first phase work can move is {phase}; this task does not touch its cards. Say in one line "
            "why it is worth doing now, or turn to that phase.")''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v5b patched")
