"""E31 (PREREG Amendment 10): E13's RATE-arm simulation with the per-question record. Each DEV prompt carries its
blind task card's questions; the reworded prompts keep them; the 36 control tasks carry the pre-registered questions.
Pass: @3 after >= before + 3 AND control top-1 moved <= 6 of 36. Writes results_e31.json."""
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_experiments as B  # noqa: E402  (the bench: DEV, PARA, the guard, drop(), fresh_state(), the Library)

m, L = B.m, B.L
cards = json.loads((HERE.parent / "taskcards" / "dev_taskcards.json").read_text(encoding="utf-8"))
QS = [tuple(c["questions"]) for c in cards]
CTRL_Q = ["VERIFY_CLAIM", "VERIFY_CLAIM", "RECORD", "VERIFY_CLAIM", "EXPLAIN", "GENERATE", "TRANSFORM", "RECORD", "GUARD",
          "FIND_CONFLICTS", "BUILD", "CHOOSE"]


def sheet(st, task, qs):
    return m.score(L, st, B.guard(task), 6, False, tuple(qs))


def teach() -> Path:
    st = B.fresh_state("e31")
    for (p, good), qs in zip(B.DEV, QS):
        s = sheet(st, p, qs)
        pool = [ln.split(" [")[0] for ln in s["pool_lines"]]
        for n in pool:
            if n in good:
                st.append({"kind": "READ", "run": s["run"], "skill": n, "sha": "-"})
                st.append({"kind": "RATE", "run": s["run"], "skill": n, "rating": "useful"})
        for n in B.names(s["chosen"]):
            if n not in good:
                st.append({"kind": "RATE", "run": s["run"], "skill": n, "rating": "unused"})
    return st.d


def on(state_dir, data):
    a1 = a3 = 0
    tops = []
    for (p, good), qs in data:
        st = m.State(Path(tempfile.mkdtemp(dir=B.WORK)))
        if state_dir is not None:
            shutil.copy2(state_dir / "ledger.jsonl", st.ledger)
        ch = B.names(sheet(st, p, qs)["chosen"])
        a1 += bool(ch[:1] and ch[0] in good)
        a3 += bool(good & set(ch[:3]))
        tops.append(ch[0] if ch else "-")
    return a1, a3, tops


rng = random.Random(13)
reworded = [((B.drop(p, rng), g), qs) for (p, g), qs in zip(B.DEV, QS)]
control = [((t, set()), (CTRL_Q[i],)) for i, grp in enumerate(B.PARA) for t in grp]
b1, b3, _ = on(None, reworded)
_, _, c0 = on(None, control)
d = teach()
a1, a3, _ = on(d, reworded)
_, _, c1 = on(d, control)
moved = sum(x != y for x, y in zip(c0, c1))
ok = a3 >= b3 + 3 and moved <= 6
out = {"verdict": "PASS" if ok else "FAIL", "before": f"@1 {b1} @3 {b3}", "after": f"@1 {a1} @3 {a3}",
       "control_moved": f"{moved}/{len(control)}", "e13_global_record": "@1 12->17, @3 19->22, control moved 13-14/36"}
print("E31", json.dumps(out))
(HERE / "results_e31.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
