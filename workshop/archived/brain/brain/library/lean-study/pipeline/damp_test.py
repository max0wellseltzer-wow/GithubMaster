"""damp_test.py: does a subagent damping line cut spawns and cost without losing tasks? (Max, 2026-11-01, open-tasks item 16)
Same prompt, opus-medium (Max's default model), interleaved, base against damp. Agent is allowed here; bench.py does not allow it,
so bench.py cannot see this effect. Waits for free RAM before each run, because the benchmark runs beside it. Skips rows the log holds.
usage: python -B damp_test.py <workdir> <log.jsonl> <trials>"""
import inspect, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psutil
from bench_tasks import TASKS as EASY
from bench_real import TASKS as REAL

DAMP = "Work directly for simple or single-file tasks. Spawn a subagent only when the work is large or truly parallel."
ARMS = {"base": [], "damp": ["--append-system-prompt", DAMP]}
TASKS = {k: EASY[k] for k in ("search", "rename")} | {k: REAL[k] for k in ("exec_stale_halt", "guard_perl_inplace")}
GATE_MB, LIMIT_S = 650, 900
work, log, trials = sys.argv[1], sys.argv[2], int(sys.argv[3])
done = set()
if os.path.exists(log):
    for line in open(log, encoding="utf-8"):
        r = json.loads(line)
        if not r.get("error"):
            done.add((r["task"], r["arm"], r["trial"]))


def run(cmd, cwd):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    try:
        return p.communicate(timeout=LIMIT_S)[0]
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        p.communicate()
        raise


def receipt(out):
    agents, final = 0, {}
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "assistant":
            agents += sum(1 for c in d["message"].get("content", []) if c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"))
        elif d.get("type") == "result":
            final = d
    return agents, final


for trial in range(trials):
    # The arm that goes first swaps each trial, so time of day and RAM do not favour one arm.
    arms = list(ARMS) if trial % 2 == 0 else list(ARMS)[::-1]
    for task, (files, prompt, verify) in TASKS.items():
        for arm in arms:
            if (task, arm, trial) in done:
                continue
            d = os.path.join(work, f"{task}_{arm}_{trial}")
            shutil.rmtree(d, ignore_errors=True)
            if callable(files):
                os.makedirs(d, exist_ok=True)
                files(d)
            else:
                for name, text in files.items():
                    f = os.path.join(d, name)
                    os.makedirs(os.path.dirname(f), exist_ok=True)
                    open(f, "w", encoding="utf-8", newline="\n").write(text)
            while psutil.virtual_memory().available // 1048576 < GATE_MB:
                time.sleep(30)
            t0 = time.time()
            rec = {"task": task, "arm": arm, "trial": trial, "free_mb": psutil.virtual_memory().available // 1048576}
            cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--max-turns", "40", "--max-budget-usd", "3",
                   "--allowedTools", "Read,Edit,Write,Grep,Glob,Bash,Agent", "--model", "opus", "--effort", "medium"] + ARMS[arm]
            try:
                agents, r = receipt(run(cmd, d))
                result = str(r.get("result") or "")
                ok = verify(d, result) if len(inspect.signature(verify).parameters) == 2 else verify(d)
                rec.update(ok=bool(ok), agents=agents, usd=round(r.get("total_cost_usd", 0), 4), turns=r.get("num_turns"), err=r.get("is_error"))
            except Exception as e:
                rec.update(ok=False, agents=0, usd=0, error=f"{type(e).__name__} {str(e)[:120]}")
            rec["sec"] = round(time.time() - t0)
            with open(log, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            print(json.dumps(rec), flush=True)
            shutil.rmtree(d, ignore_errors=True)
print("DAMP-DONE")
