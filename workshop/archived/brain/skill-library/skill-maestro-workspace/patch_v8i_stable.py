"""v8i (argv[1] = maestro.py), crafting pass 2: the stability ensemble (PREREG Amendment 14, E34 PASS: STABLE picks
labelled-good 11/34 = 0.32 vs unstable 24/260 = 0.09, Fisher one-sided p 0.0006). Each chosen pick is scored again
on the task with one sentence (or one word-third) left out, at most 4 variants; a pick in >= 75% of the variants'
top 6 is marked STABLE on the sheet. Display only: it never moves a rank."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''def stay_inside(task: str) -> list[str]:''', '''def task_parts(task: str) -> list[str]:
    """The task's sentences; a one-sentence task is cut into three word-thirds (E34's split)."""
    import math
    ps = [x.strip() for x in re.split(r"(?<=[.?!])\\s+|\\n+", task) if x.strip()]
    if len(ps) >= 2:
        return ps
    w = task.split()
    k = max(1, math.ceil(len(w) / 3))
    return [" ".join(w[i:i + k]) for i in range(0, len(w), k)]


def stability(lib, task: str, names: list[str], stats: dict, favs: set) -> dict[str, float]:
    """Share of leave-one-part-out variants whose top 6 still holds each name (STABLE at >= 0.75; E34)."""
    ps = task_parts(task)
    variants = [" ".join(ps[:i] + ps[i + 1:]) for i in range(min(4, len(ps)))] if len(ps) > 1 else []
    tops = []
    for v in variants:
        if v.strip():
            pool = lib.fused(v)[:POOL]
            tops.append({c["name"] for c in select(weigh(pool, stats, favs), 6, lib.family)[0]})
    return {n: (sum(n in tp for tp in tops) / len(tops) if tops else 1.0) for n in names}


def stay_inside(task: str) -> list[str]:''')
rep('''    reads = {(r["skill"], r.get("sha")) for r in st.rows() if r.get("kind") == "READ"}
    cards = load_cards()''', '''    reads = {(r["skill"], r.get("sha")) for r in st.rows() if r.get("kind") == "READ"}
    stab = stability(lib, task, [c["name"] for c in chosen], st.stats(questions), st.favourites()) if not lib.quick else {}
    for c in chosen:
        c["stability"] = stab.get(c["name"])
    cards = load_cards()''')
rep('''        L.append(f"{i:>4} {c['name']:<30} {c['total']:<6} {c['fit']:<5} {c['use']:<5} {c['fasc']:<5} {c['fav']:<4} "
                 f"[{'T' if c.get('tool') else 'D'}] {c.get('lines', 0):>4}  {c.get('grade', 'S3')}    {why}")''',
    '''        L.append(f"{i:>4} {c['name']:<30} {c['total']:<6} {c['fit']:<5} {c['use']:<5} {c['fasc']:<5} {c['fav']:<4} "
                 f"[{'T' if c.get('tool') else 'D'}] {c.get('lines', 0):>4}  {c.get('grade', 'S3')}    {why}")
        if c.get("stability") is not None:
            L.append(f"       {'STABLE' if c['stability'] >= 0.75 else 'unstable'}: in {c['stability']:.0%} of the "
                     "leave-one-sentence-out readings (E34: stable picks were right 3x as often)")''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    ok.append(task_parts("Fix the plan. Then land it!") == ["Fix the plan.", "Then land it!"]
              and task_parts("one two three four five six") == ["one two", "three four", "five six"])
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8i patched")
