import glob, json, os, statistics as st, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench import TASKS, R
cell = collections.defaultdict(list)
for f in glob.glob(R + "/*.json"):
    arm, task, i = os.path.basename(f)[:-5].rsplit(".", 2)
    d = json.load(open(f))
    if "error" in d or "total_cost_usd" not in d:
        cell[arm, task].append((None, False, 0, str(d.get("error", ""))[:60])); continue
    ans = d.get("result") or ""
    if ans.startswith("You've hit your") or d.get("is_error"):     # the account's limit, not an answer
        cell[arm, task].append((None, False, 0, "limit: " + ans[:40])); continue
    cell[arm, task].append((d["total_cost_usd"], bool(TASKS[task][1](ans)), d.get("num_turns", 0), ans[:40].replace("\n", "|")))
arms = sorted({a for a, _ in cell})
base = {t: st.median([x[0] for x in cell["default", t] if x[0]]) for t in TASKS if cell.get(("default", t))}
rows = []
for a in arms:
    line, tot, ok, n, errs, nt = [], 0, 0, 0, 0, 0
    for t in TASKS:
        xs = cell.get((a, t), []); c = [x[0] for x in xs if x[0] is not None]
        errs += sum(x[0] is None for x in xs); ok += sum(x[1] for x in xs); n += sum(x[0] is not None for x in xs)
        m = st.median(c) if c else float("nan")
        if t in base and c: tot += m / base[t]; nt += 1
        line.append(f"{t} {sum(x[1] for x in xs)}/{len(c)} ${m:.4f}")
    rows.append((tot / nt if nt else float("nan"), a, ok, n, errs, [l for l in line if " 0/0 " not in l]))
for r, a, ok, n, errs, line in sorted(rows, key=lambda r: (r[0] != r[0], r[0])):
    print(f"{a:15} cost v default {r*100-100:+5.0f}%  right {ok}/{n}  err {errs}  " + "  ".join(line))
if "-v" in sys.argv:
    for k, xs in sorted(cell.items()):
        for x in xs:
            if not x[1]: print("  WRONG", k, x)
