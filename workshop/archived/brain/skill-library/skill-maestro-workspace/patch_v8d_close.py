"""v8d (argv[1] = maestro.py): `close RUN "why"` - a run whose picks were never used for work (a demo, a cache test,
a repeated run) is closed with a reason instead of being rated. Closed runs leave the AUDIT DEBT line; nothing is
counted for or against their skills."""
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
    python maestro.py close <run_id> "why"                      # a run never used for work: leaves the audit debt, counts for nothing
''')
rep('''    debt = [r["run"] for r in st.rows() if r.get("kind") == "SCORE" and r.get("chosen")
            and not any((r["run"], n) in rated for n in r["chosen"])]''',
    '''    closed = {r["run"] for r in st.rows() if r.get("kind") == "CLOSE"}
    debt = [r["run"] for r in st.rows() if r.get("kind") == "SCORE" and r.get("chosen") and r["run"] not in closed
            and not any((r["run"], n) in rated for n in r["chosen"])]''')
rep('''    if cmd in ("read", "try", "fit", "taste") and len(pos) > 1 and not any(''',
    '''    if cmd in ("read", "try", "fit", "taste", "close") and len(pos) > 1 and not any(''')
rep('''    elif cmd == "metrics":''', '''    elif cmd == "close" and len(pos) > 2:
        st.append({"kind": "CLOSE", "run": pos[1], "why": " ".join(pos[2:])[:300], "t": int(time.time())})
        print(f"CLOSED {pos[1]} without ratings: {' '.join(pos[2:])[:120]}")
    elif cmd == "metrics":''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8d patched")
