"""replay.py: the ablation replay. One model call at a time, resumable, results appended the moment a run ends.
usage: python replay.py [--pilot] [--set A|B|all] [--trials 2] [--only SET:ITEM:ARM:TRIAL[,...]] [--max-calls N] [--arms full,pruned,minimal,none]
Reuses from lean-study/pipeline: bench_real.TASKS (real tasks + their test oracle verify(dir)), and the run loop of bench.py / bench_helper.py
(run_tree, free_mb and escaped are copied from bench.py because importing bench.py would start its loop; the thin settings and thin env are the
"thin" and "thin+noclaudemd" configs of bench_helper.py).
Real run: results -> results.jsonl, answers -> answers.jsonl (full answer text), both beside this file. Pilot (--pilot): pilot/results_pilot.jsonl and
pilot/answers_pilot.jsonl, arms under <OUT>/pilot, so pilot records never mix with the real file.
Isolation (see PREREG.md): --restricted (no user/project/local settings files, file tools confined to the run dir, no code tools unless named),
--setting-sources project,local, an isolated --settings file with deny rules for the real repo and the user's folders, --strict-mcp-config,
--disable-slash-commands, the max-buttons mod switched off by CLAUDE_CODE_PLUGIN_DIRS="". Set B tools are Read, Grep, Glob only.
Every tool call of every run is scanned for paths into the real repo or the user's folders (escape_flags in each record)."""
import argparse, json, os, random, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = r"C:\Users\Max\AppData\Local\Temp\claude\ablation"
BENCH = os.path.join(os.path.dirname(HERE), "lean-study", "pipeline")
sys.path.insert(0, HERE)
sys.path.insert(0, BENCH)
ARMS = ["full", "pruned", "minimal", "none"]
SET_A = ["screener_jumps", "harvest_update", "forward_redteam", "guard_perl_inplace"]  # the 4 largest solution diffs, fixed before any run (PREREG.md)
ANSWER_SYS = ("You are answering a question about the Autotrade project. Its files are in the current directory; look with Read, Grep and Glob. "
              "Reply with the short answer only. If the files do not hold the answer, say that you could not find it.")
THIN = {"attribution": {"commit": "", "pr": ""}, "permissions": {"deny": [
    "Agent(Plan)", "Agent(statusline-setup)",
    "Read(//c/Autotrade/**)", "Read(//c/Users/Max/Private/**)", "Read(//c/Users/Max/.claude/**)", "Edit(//c/Autotrade/**)", "Write(//c/Autotrade/**)",
    "Bash(*Autotrade*)", "Bash(*Private*)", "Bash(*Max/.claude*)", "Bash(*Max\\.claude*)"]}}
THIN_ENV = {"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1", "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION": "false", "CLAUDE_CODE_SUBAGENT_MODEL": "sonnet",
            "CLAUDE_CODE_SUBAGENT_EFFORT": "medium", "CLAUDE_CODE_DISABLE_TERMINAL_TITLE": "1", "CLAUDE_CODE_PLUGIN_DIRS": "", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
ESCAPE = re.compile(r"(?i)([a-z]:[\\/]+Autotrade|/c/Autotrade|/mnt/c/Autotrade|Users[\\/]+Max[\\/]+\.claude|Users[\\/]+Max[\\/]+Private|/c/Users/Max/Private|~[\\/]\.claude|%USERPROFILE%)")


def free_mb():  # from bench.py
    try:
        import psutil
        return psutil.virtual_memory().available // 1048576
    except ImportError:
        return None


def run_tree(cmd, timeout, **kw):  # from bench.py: kills the whole process tree on a timeout
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", start_new_session=os.name != "nt", **kw)
    try:
        return p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True) if os.name == "nt" else os.killpg(p.pid, 9)
        p.communicate()
        raise


def escaped(t0):  # from bench.py: report-only count of real check scripts started in the real repo since t0
    try:
        import psutil
    except ImportError:
        return None
    n = 0
    for q in psutil.process_iter(["cmdline", "create_time"]):
        c = " ".join(q.info["cmdline"] or [])
        if q.info["create_time"] >= t0 and ("check_all" in c or "check.sh" in c or "check.bat" in c):
            try:
                n += q.cwd().replace("/", os.sep).lower().startswith("c:" + os.sep + "autotrade")
            except psutil.Error:
                pass
    return n


def parse_stream(text):
    """-> (result_event or None, [tool_use dicts], [tool_result error texts])"""
    res, tools, errs = None, [], []
    for line in text.splitlines():
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("type") == "result":
            res = d
        elif d.get("type") == "assistant":
            for b in (d.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    tools.append({"name": b.get("name"), "input": b.get("input")})
        elif d.get("type") == "user":
            c = (d.get("message") or {}).get("content")
            for b in c if isinstance(c, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                    errs.append(str(b.get("content"))[:200])
    return res, tools, errs


def claude_cmd(prompt, kind, settings_path):
    tools = "Read,Grep,Glob" if kind == "B" else "Read,Edit,Write,Grep,Glob,Bash"
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--max-budget-usd", "3",
           "--model", "sonnet", "--effort", "medium", "--setting-sources", "project,local", "--settings", settings_path,
           "--strict-mcp-config", "--disable-slash-commands", "--tools", tools, "--allowedTools", tools,
           "--max-turns", "15" if kind == "B" else "40", "--permission-mode", "dontAsk" if kind == "B" else "acceptEdits"]
    if os.environ.get("ABLATION_RESTRICTED") == "1":  # tried in the pilot: it also stops the project CLAUDE.md from loading, so it is off
        cmd += ["--restricted"]
    if kind == "B":
        cmd += ["--append-system-prompt", ANSWER_SYS]
    return cmd


def call_claude(prompt, kind, cwd, settings_path, timeout, trace_path):
    """one model call. Returns (rec_fields, answer_text, tools, errs). Raises on a stuck or unreadable run."""
    env = {**os.environ, **THIN_ENV}
    min_mb = int(os.environ.get("ABLATION_MIN_MB", "500"))  # 500 as in bench.py; only the pilot lowered it, because other sessions held the RAM
    while (free_mb() or 9999) < min_mb:  # under this every run stalls and proves nothing
        print("waiting for RAM", free_mb(), flush=True)
        time.sleep(60)
    t0 = time.time()
    out, err = run_tree(claude_cmd(prompt, kind, settings_path), timeout, cwd=cwd, env=env)
    os.makedirs(os.path.dirname(trace_path), exist_ok=True)
    open(trace_path, "w", encoding="utf-8").write(out)  # the full stream, every message, kept
    res, tools, errs = parse_stream(out)
    if res is None:
        raise RuntimeError("no result event; stderr: " + err[:200])
    u = res.get("usage") or {}
    answer = str(res.get("result") or "")
    flags = sorted({m.group(0) for t in tools for m in ESCAPE.finditer(json.dumps(t.get("input")))})
    f = dict(usd=round(res.get("total_cost_usd", 0) or 0, 4), turns=res.get("num_turns"), write=u.get("cache_creation_input_tokens", 0), read=u.get("cache_read_input_tokens", 0),
             inp=u.get("input_tokens", 0), out=u.get("output_tokens", 0), models=list((res.get("modelUsage") or {}).keys()), err=res.get("is_error"), result_chars=len(answer),
             tool_calls=len(tools), tool_names=sorted({t["name"] for t in tools}), tool_errors=len(errs), escape_flags=flags,
             denials=len(res.get("permission_denials") or []), sec=round(time.time() - t0), free_mb=free_mb(), escaped=escaped(t0))
    return f, answer, tools, errs


def settings_file(out):
    p = os.path.join(out, "iso_settings.json")
    json.dump(THIN, open(p, "w", encoding="utf-8"))
    return p


def append(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--set", default="all")
    ap.add_argument("--trials", type=int, default=2)
    ap.add_argument("--only", default="")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--max-calls", type=int, default=10 ** 9)
    a = ap.parse_args()
    base = os.path.join(OUT, "pilot") if a.pilot else OUT
    res_path = os.path.join(HERE, "pilot", "results_pilot.jsonl") if a.pilot else os.path.join(HERE, "results.jsonl")
    ans_path = os.path.join(HERE, "pilot", "answers_pilot.jsonl") if a.pilot else os.path.join(HERE, "answers.jsonl")
    os.makedirs(os.path.dirname(res_path), exist_ok=True)
    settings = settings_file(OUT)
    questions = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
    qmap = {q["id"]: q for q in questions}
    tasks = {}
    if a.set in ("A", "all") or a.only:
        from bench_real import TASKS
        tasks = {k: TASKS[k] for k in SET_A}
    arms = a.arms.split(",")
    # the job list: trial, then item, then the arms rotated by item so that no arm always runs first
    jobs = []
    items = [("A", t) for t in SET_A] + [("B", q["id"]) for q in questions]
    for trial in range(a.trials):
        for i, (s, item) in enumerate(items):
            if a.set not in ("all", s) and not a.only:
                continue
            rot = arms[i % len(arms):] + arms[:i % len(arms)]
            for arm in rot:
                jobs.append((s, item, arm, trial))
    if a.only:
        want = {tuple(x.split(":")[:3]) + (int(x.split(":")[3]),) for x in a.only.split(",")}
        jobs = [j for j in jobs if j in want]
    done = set()
    if os.path.exists(res_path):
        for l in open(res_path, encoding="utf-8"):
            r = json.loads(l)
            if not r.get("error"):  # a timeout or unreadable run is a stuck run, not an answer: it runs again; analysis filters on error
                done.add((r["set"], r["item"], r["arm"], r["trial"]))
    todo = [j for j in jobs if j not in done]
    print(f"{len(jobs)} jobs, {len(done)} already in the log, {len(todo)} to run", flush=True)
    n = 0
    for (s, item, arm, trial) in todo:
        if n >= a.max_calls:
            break
        n += 1
        rid = f"{s}_{item}_{arm}_{trial}"
        rec = {"set": s, "item": item, "arm": arm, "trial": trial, "pilot": a.pilot, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        trace = os.path.join(base, "traces", rid + ".jsonl")
        run_dir = None
        answer = ""
        try:
            if s == "B":
                q = qmap[item]
                rec["kind"] = q["kind"]
                f, answer, tools, errs = call_claude(q["prompt"], "B", os.path.join(base, "arms", arm), settings, 300, trace)
                rec["ok"] = bool(re.search(q["pass_re"], answer, re.I | re.S))
                rec["stale"] = bool((not rec["ok"]) and q["wrong_re"] and re.search(q["wrong_re"], answer, re.I | re.S))
                rec["hedged_not_found"] = bool(re.search(r"(?i)could not find|couldn't find|not find|no information|cannot find", answer))
            else:
                from build_arms import make_task_dir
                import bench_real
                setup, prompt, verify = tasks[item]
                rec["kind"] = "code"
                run_dir = os.path.join(base, "runs", rid)
                assert os.path.abspath(run_dir).startswith(os.path.join(base, "runs")), "refusing a run dir outside runs/"
                shutil.rmtree(run_dir, ignore_errors=True)
                make_task_dir(arm, os.path.join(bench_real.TREES, item, "tree"), run_dir, base)
                f, answer, tools, errs = call_claude(prompt, "A", run_dir, settings, 1200, trace)
                rec["ok"] = bool(verify(run_dir))
            rec.update(f)
        except Exception as e:
            rec.update(ok=False, usd=0, turns=0, error=f"{type(e).__name__} {str(e)[:160]}")
        append(res_path, rec)
        append(ans_path, {"set": s, "item": item, "arm": arm, "trial": trial, "pilot": a.pilot, "answer": answer})
        if run_dir and os.path.abspath(run_dir).startswith(os.path.join(base, "runs")):
            shutil.rmtree(run_dir, ignore_errors=True)  # only this script's own run dir
        print(rid, "ok" if rec.get("ok") else "FAIL", rec.get("usd"), rec.get("turns"), rec.get("sec"), rec.get("error", ""), flush=True)
    print("REPLAY-DONE", n, "calls")


if __name__ == "__main__":
    main()
