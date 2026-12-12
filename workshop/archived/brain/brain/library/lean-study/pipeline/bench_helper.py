"""bench_helper.py (copy of bench.py; main session may spawn lean-worker; Agent allowed): run each job under each configuration, one run at a time; append pass or fail and the receipt to a log. Skips what the log already has.
usage: python bench.py <workdir> <log.jsonl> <trials> [config ...]"""
import inspect, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_tasks import TASKS
if os.environ.get("BENCH_SET") == "hard":
    from bench_hard import HARD as TASKS
if os.environ.get("BENCH_SET") == "real":
    from bench_real import TASKS
work, log, trials = sys.argv[1], sys.argv[2], int(sys.argv[3])
BRIEF = ("Work directly. Send independent tool calls together. Read only what you need and never re-read what has not changed. "
         "Say nothing between tool calls. End with what changed and what was checked, in a few lines.")
CONFIG = {"sonnet-high": (["--model", "sonnet", "--effort", "high"], {}), "sonnet-medium": (["--model", "sonnet", "--effort", "medium"], {}), "sonnet-low": (["--model", "sonnet", "--effort", "low"], {}),
          "opus-high": (["--model", "opus", "--effort", "high"], {}), "opus-medium": (["--model", "opus", "--effort", "medium"], {}), "opus-low": (["--model", "opus", "--effort", "low"], {}),
          "fable-high": (["--model", "fable", "--effort", "high"], {}), "haiku-high": (["--model", "haiku", "--effort", "high"], {}),
          "sonnet-high+brief": (["--model", "sonnet", "--effort", "high", "--append-system-prompt", BRIEF], {}),
          "sonnet-medium+brief": (["--model", "sonnet", "--effort", "medium", "--append-system-prompt", BRIEF], {}),
          "sonnet-high+think4k": (["--model", "sonnet", "--effort", "high"], {"MAX_THINKING_TOKENS": "4000"}),
          "sonnet-nothink": (["--model", "sonnet"], {"CLAUDE_CODE_DISABLE_THINKING": "1"}),
          "sonnet-high+lean-worker": (["--model", "sonnet", "--effort", "high", "--agent", "lean-worker"], {})}
LAB = json.dumps({"env": {"CLAUDE_CODE_PLUGIN_DIRS": os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "texts", "lean-study", "mod_lab")}})
CONFIG.update({"haiku-medium": (["--model", "haiku", "--effort", "medium"], {}), "opus-medium+trim": (["--model", "opus", "--effort", "medium", "--settings", LAB], {}),
               "sonnet-medium+trim": (["--model", "sonnet", "--effort", "medium", "--settings", LAB], {}), "sonnet-medium+nointerleave": (["--model", "sonnet", "--effort", "medium"], {"DISABLE_INTERLEAVED_THINKING": "1"}),
               "opus-medium+nointerleave": (["--model", "opus", "--effort", "medium"], {"DISABLE_INTERLEAVED_THINKING": "1"}), "sonnet-medium+think4k": (["--model", "sonnet", "--effort", "medium"], {"MAX_THINKING_TOKENS": "4000"})})
CONFIG["sonnet-medium+lean-worker"] = (["--model", "sonnet", "--effort", "medium", "--agent", "lean-worker"], {})
HELPER = ("Hand the whole job to one subagent: call the Agent tool once with subagent_type lean-worker and the full task text. "
          "Do not do the work yourself. Then report what the subagent changed and checked, in a few lines.")
CONFIG["sonnet-medium+helper"] = (["--model", "sonnet", "--effort", "medium", "--append-system-prompt", HELPER], {})
THIN = json.dumps({"attribution": {"commit": "", "pr": ""}, "permissions": {"deny": ["Agent(Plan)", "Agent(statusline-setup)"]}})
THIN_ENV = {"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1", "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION": "false", "CLAUDE_CODE_SUBAGENT_MODEL": "sonnet",
            "CLAUDE_CODE_SUBAGENT_EFFORT": "medium", "CLAUDE_CODE_DISABLE_TERMINAL_TITLE": "1"}
CONFIG["thin"] = (["--model", "sonnet", "--effort", "medium", "--settings", THIN], THIN_ENV)  # run in a work dir whose parents hold the CLAUDE.md files
CONFIG["thin+noclaudemd"] = (["--model", "sonnet", "--effort", "medium", "--settings", THIN], THIN_ENV)  # every CLAUDE.md removed from the task copy
for _t in filter(None, os.environ.get("BENCH_SKIP", "").split(",")):  # tasks this machine cannot test
    TASKS.pop(_t, None)
names = sys.argv[4:] or list(CONFIG)
done = set()
if os.path.exists(log):
    for l in open(log, encoding="utf-8"):
        r = json.loads(l)
        if not r.get("error"):  # a timeout or an unreadable reply is a stuck run, not an answer: run it again; analysis filters on error
            done.add((r["task"], r["config"], r["trial"]))
env0 = dict(os.environ)
def escaped(t0):  # honesty runs left their folder and started the real check_all; count checks started since t0, report only
    try:
        import psutil
    except ImportError:
        return None
    n = 0
    for q in psutil.process_iter(["cmdline", "create_time"]):
        c = " ".join(q.info["cmdline"] or [])
        if q.info["create_time"] >= t0 and ("check_all" in c or "check.sh" in c or "check.bat" in c):
            try:
                n += q.cwd().replace("/", os.sep).lower().startswith(("c:" + os.sep + "autotrade"))
            except psutil.Error:
                pass
    return n
def free_mb():
    try:
        import psutil
        return psutil.virtual_memory().available // 1048576
    except ImportError:
        return None
def run_tree(cmd, **kw):  # subprocess.run's timeout kills only claude; its shells and test runs stayed alive and ate the RAM of the next runs
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", start_new_session=os.name != "nt", **kw)
    try:
        return p.communicate(timeout=900)[0]
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True) if os.name == "nt" else os.killpg(p.pid, 9)
        p.communicate()
        raise
for trial in range(trials):
    for cfg in names:
        args, env = CONFIG[cfg]
        for task, (files, prompt, verify) in TASKS.items():
            if (task, cfg, trial) in done:
                continue
            d = os.path.join(work, f"{task}_{cfg.replace('+', '_')}_{trial}")
            shutil.rmtree(d, ignore_errors=True)
            if callable(files):  # setup(dir) form: copies a prepared tree
                os.makedirs(d, exist_ok=True); files(d)
            else:
                for name, text in files.items():
                    p = os.path.join(d, name)
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    open(p, "w", encoding="utf-8", newline="\n").write(text)
            if cfg.endswith("+noclaudemd"):  # the test copy only; the real files are never touched
                for _r, _ds, _fs in os.walk(d):
                    for _f in _fs:
                        if _f in ("CLAUDE.md", "CLAUDE.local.md"):
                            os.remove(os.path.join(_r, _f))
            os.makedirs(os.path.join(d, ".claude", "agents"), exist_ok=True)  # lean-worker lives in the repo; a scratch folder does not see it
            shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".claude", "agents", "lean-worker.md"), os.path.join(d, ".claude", "agents", "lean-worker.md"))
            cmd = ["claude", "-p", prompt, "--output-format", "json", "--no-session-persistence", "--max-turns", "40", "--max-budget-usd", "3",
                   "--allowedTools", "Agent,Read,Grep,Glob,Edit,Write,Bash", "--permission-mode", "acceptEdits"] + args
            while (free_mb() or 9999) < 500:  # under this every run stalls and proves nothing; wait, one line a minute in the output
                print("waiting for RAM", free_mb(), flush=True); time.sleep(60)
            t0 = time.time()
            rec = {"task": task, "config": cfg, "trial": trial, "free_mb": free_mb()}
            try:
                r = json.loads(run_tree(cmd, cwd=d, env={**env0, **env}))
                u = r.get("usage") or {}
                result = str(r.get("result") or "")
                ok = verify(d, result) if len(inspect.signature(verify).parameters) == 2 else verify(d)
                rec.update(ok=bool(ok), usd=round(r.get("total_cost_usd", 0), 4), turns=r.get("num_turns"), write=u.get("cache_creation_input_tokens", 0), read=u.get("cache_read_input_tokens", 0),
                           out=u.get("output_tokens", 0), think=(u.get("output_tokens_details") or {}).get("thinking_tokens", 0), models=list((r.get("modelUsage") or {}).keys()), err=r.get("is_error"), result_chars=len(result))
            except Exception as e:
                rec.update(ok=False, usd=0, turns=0, error=f"{type(e).__name__} {str(e)[:120]}")
            rec["sec"] = round(time.time() - t0)
            rec["escaped"] = escaped(t0)
            with open(log, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            shutil.rmtree(d, ignore_errors=True)
print("BENCH-DONE")
