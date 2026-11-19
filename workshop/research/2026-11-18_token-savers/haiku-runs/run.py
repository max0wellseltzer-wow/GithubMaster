import json, subprocess, sys, os, time
from concurrent.futures import ThreadPoolExecutor
S = os.path.dirname(os.path.abspath(__file__))
TASKS = {
 "layout":   ("For each top-level folder of this repo, say in one line what it holds. Do not read more than you need.", ["skill-library", "protocols", "brain_"]),
 "handoff":  ("Which files make up the handoff tooling in this repo (code and its tests), and what does each do? One line per file.", ["handoff.py", "test_handoff.py"]),
 "blast":    ("I am going to change the signature of load() in brain/ask.py. Which files and functions must I check? List path:function.", ["recall.py"]),
}
def run(job):
    arm, task, rep = job
    env = dict(os.environ)
    t = time.time()
    p = subprocess.run(["claude", "-p", TASKS[task][0], "--model", "haiku", "--output-format", "stream-json", "--verbose",
                        "--allowedTools", "Read,Grep,Glob,Bash", "--max-turns", "25"],
                       cwd=os.path.join(S, arm), capture_output=True, text=True, timeout=600, env=env)
    r, tools = None, []
    for line in p.stdout.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "result":
            r = e
        for b in (e.get("message", {}).get("content") or []) if e.get("type") == "assistant" else []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                c = json.dumps(b.get("input", {}))
                tools.append("card" if "fractal.py" in c else b.get("name"))
    if not r:
        return {"arm": arm, "task": task, "rep": rep, "error": (p.stdout + p.stderr)[-300:]}
    u = r.get("usage", {})
    its = u.get("iterations") or [u]
    seen = sum(i.get("input_tokens", 0) + i.get("cache_read_input_tokens", 0) + i.get("cache_creation_input_tokens", 0) for i in its)
    ans = r.get("result") or ""
    return {"arm": arm, "task": task, "rep": rep, "ok": all(w in ans for w in TASKS[task][1]), "turns": r.get("num_turns"),
            "cost": r.get("total_cost_usd"), "in_all": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0),
            "out": u.get("output_tokens"), "secs": round(time.time() - t), "tools": " ".join(tools), "answer": ans[:5000].replace("\n", " ")}
jobs = [(arm, task, rep) for rep in range(int(sys.argv[1])) for task in TASKS for arm in ("plain", "fractal")]
with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(run, jobs))
json.dump(rows, open(os.path.join(S, "results.json"), "w"), indent=1)
for r in rows: print(r)
