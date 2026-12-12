"""The same levers on a long session: 7 turns in one session (`claude -p`, then `--resume`), each turn one question
of arms.py's task after a forced read of a big file, so tool results pile up the way a long project's do.

    python long.py <work folder> <rows.tsv> [arm ...] [--runs N] [--model haiku] [--jobs 4]

Row: arm, run, right of 7, turns, list $ of the whole session (the last turn's running total: `claude -p --resume`
reports the session so far), and the largest prompt any turn held (input + cache read + cache written).
"""
import json, os, re, subprocess, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import arms

BIG = ["loadout/settings_merge.py", "loadout/kits/shrink/trim/trim.pointer/trim_pointer.py", "loadout/kits/limit/budget/budget.bill/bill.py",
       "loadout/kits/limit/budget/budget.fresh/install.py", "loadout/kits/remember/packet/packet.receipts/install.py",
       "loadout/kits/limit/budget/budget.meter/install.py", "loadout/kits/limit/tools/tools.lean/install.py"]
QS = [l.split(": ", 1)[1] for l in arms.Q.splitlines()[1:]]

def session(w, name, i, model, truth):
    flags, env, settings = arms.arm(name)
    sid, right, held, cost, turns = None, 0, 0, 0.0, 0
    for k, (q, big) in enumerate(zip(QS, BIG), 1):
        ask = f"First run `cat {big}` and say its first line in under ten words. Then answer: {q} End with one line `A: <answer>`."
        cmd = ["claude", "-p", ask, "--model", model, "--output-format", "json", "--allowedTools", "Bash,Read,Grep,Glob",
               "--settings", json.dumps(settings), *flags] + (["--resume", sid] if sid else [])
        try:
            p = subprocess.run(cmd, cwd=w, env={**os.environ, **env}, capture_output=True, text=True, timeout=400, stdin=subprocess.DEVNULL)
            d = json.loads(p.stdout)
        except Exception as e:
            return [name, i, "ERR", k, type(e).__name__, ""]
        sid = d.get("session_id"); u = d.get("usage", {})
        held = max(held, u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0))
        cost = d.get("total_cost_usd", 0); turns += d.get("num_turns", 0)
        got = re.findall(r"A:\s*`?([^`\n]+?)`?\s*$", str(d.get("result", "")), re.M)
        right += bool(got and got[-1].strip().strip(".").lower().endswith(truth[k - 1].lower()))
    return [name, i, right, turns, round(cost, 5), held]

if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, dflt: a[a.index(k) + 1] if k in a else dflt
    runs, model, jobs = int(opt("--runs", 3)), opt("--model", "haiku"), int(opt("--jobs", 4))
    pos = [x for j, x in enumerate(a) if not x.startswith("--") and (j == 0 or not a[j - 1].startswith("--"))]
    w, out, names = pos[0], Path(pos[1]), pos[2:]
    truth = arms.truths(w)
    with cf.ThreadPoolExecutor(jobs) as ex, out.open("a") as f:
        for row in ex.map(lambda t: session(w, t[0], t[1], model, truth), [(n, i) for i in range(1, runs + 1) for n in names]):
            f.write("\t".join(map(str, row)) + "\n"); f.flush(); print(*row, sep="\t", flush=True)
