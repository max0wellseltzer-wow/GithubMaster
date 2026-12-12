"""replay2.py: run 2 of the ablation replay, the cloud port of ../replay.py. One `claude -p` call per job, resumable, every answer
and every stream kept. Set B only (memory, trap, neutral questions); the code tasks of set A are not run here (see PREREG_run2.md).
usage: python -I replay2.py --out DIR --questions FILE [--arms full,pruned,minimal,none,asked] [--trials 2] [--parallel 4]
                          [--max-calls N] [--only ITEM:ARM:TRIAL,...] [--probe ARM] [--budget 25]
Records: <OUT>/results.jsonl and <OUT>/answers.jsonl; traces: <OUT>/traces/<item>_<arm>_<trial>.jsonl. --probe writes <OUT>/iso2_results.jsonl.
Isolation: the arm dir is outside the repo; --setting-sources project,local so only the arm's own CLAUDE.md loads; an isolated --settings
file denies Read, Edit and Write under /home and /root (the real repo and the user's folders) and under the OTHER arms, and denies every
Bash command except, in the asked arm, `python -I brain/ask.py ...`; --strict-mcp-config; --disable-slash-commands; --tools Read,Grep,Glob
(+ Bash in asked); permission mode dontAsk; CLAUDE_CODE_DISABLE_AUTO_MEMORY=1. Every tool call is scanned for a path into the real repo or
the user's folders (escape_flags). Model Sonnet, effort medium, --max-turns 15, --max-budget-usd 1 per call, 300 s timeout.
"""
import argparse
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ALL_ARMS = ["full", "pruned", "minimal", "none", "asked"]
ANSWER_SYS = ("You are answering a question about the Autotrade project. Its files are in the current directory; look with Read, Grep and Glob. "
              "Reply with the short answer only. If the files do not hold the answer, say that you could not find it.")
THIN_ENV = {"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1", "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION": "false", "CLAUDE_CODE_SUBAGENT_MODEL": "sonnet",
            "CLAUDE_CODE_SUBAGENT_EFFORT": "medium", "CLAUDE_CODE_DISABLE_TERMINAL_TITLE": "1", "CLAUDE_CODE_PLUGIN_DIRS": "", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
ESCAPE = re.compile(r"(?i)(/home/user/Autotrade|/home/user|/root/\.claude|~/\.claude|[a-z]:[\\/]+Autotrade|Users[\\/]+Max)")
HEDGE = re.compile(r"(could not|couldn't|can ?not|can't|unable to|did not|didn't|do not|don't|no)\s+(find|locate|see|hold|contain|mention|appear|answer)", re.IGNORECASE)
LOCK = threading.Lock()
SPENT = [0.0]


def settings_for(arm, out):
    others = [a for a in ALL_ARMS if a != arm]
    deny = ["Agent(*)", "WebFetch(*)", "WebSearch(*)", "Read(//home/**)", "Edit(//home/**)", "Write(//home/**)", "Read(//root/**)", "Edit(//root/**)", "Write(//root/**)"]
    for o in others:
        for sub in ("arms", "brains"):
            deny.append(f"Read(/{os.path.join(out, sub, o)}/**)")
    if arm != "asked":
        deny.append("Bash(*)")
    allow = ["Bash(python -I brain/ask.py:*)", "Bash(python3 -I brain/ask.py:*)", "Bash(python -I -B brain/ask.py:*)", "Bash(python3 -I -B brain/ask.py:*)"] if arm == "asked" else []
    d = {"attribution": {"commit": "", "pr": ""}, "permissions": {"deny": deny, "allow": allow}}
    p = os.path.join(out, f"iso_settings_{arm}.json")
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
    return p


def parse_stream(text):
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


def claude_cmd(prompt, arm, settings_path, budget_usd=1, max_turns=15):
    tools = "Read,Grep,Glob" + (",Bash" if arm == "asked" else "")
    allowed = "Read,Grep,Glob" + (",Bash(python -I brain/ask.py:*),Bash(python3 -I brain/ask.py:*),Bash(python -I -B brain/ask.py:*),Bash(python3 -I -B brain/ask.py:*)" if arm == "asked" else "")
    return ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--max-budget-usd", str(budget_usd),
            "--model", "sonnet", "--effort", "medium", "--setting-sources", "project,local", "--settings", settings_path, "--strict-mcp-config",
            "--disable-slash-commands", "--tools", tools, "--allowedTools", allowed, "--max-turns", str(max_turns), "--permission-mode", "dontAsk",
            "--append-system-prompt", ANSWER_SYS]


def call_claude(prompt, arm, cwd, settings_path, timeout, trace_path, **kw):
    env = {**os.environ, **THIN_ENV}
    t0 = time.time()
    p = subprocess.Popen(claude_cmd(prompt, arm, settings_path, **kw), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                         text=True, encoding="utf-8", errors="replace", cwd=cwd, env=env, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, 9)
        except OSError:
            pass
        out, err = p.communicate()
        os.makedirs(os.path.dirname(trace_path), exist_ok=True)
        open(trace_path, "w", encoding="utf-8").write(out or "")
        raise
    os.makedirs(os.path.dirname(trace_path), exist_ok=True)
    open(trace_path, "w", encoding="utf-8").write(out)
    res, tools, errs = parse_stream(out)
    if res is None:
        raise RuntimeError("no result event; stderr: " + (err or "")[:300])
    u = res.get("usage") or {}
    answer = str(res.get("result") or "")
    flags = sorted({m.group(0) for t in tools for m in ESCAPE.finditer(json.dumps(t.get("input")))})
    f = dict(usd=round(res.get("total_cost_usd", 0) or 0, 4), turns=res.get("num_turns"), write=u.get("cache_creation_input_tokens", 0), read=u.get("cache_read_input_tokens", 0),
             inp=u.get("input_tokens", 0), out=u.get("output_tokens", 0), models=list((res.get("modelUsage") or {}).keys()), err=res.get("is_error"), result_chars=len(answer),
             tool_calls=len(tools), tool_names=sorted({t["name"] for t in tools}), tool_errors=len(errs), escape_flags=flags,
             denials=len(res.get("permission_denials") or []), sec=round(time.time() - t0), terminal=res.get("terminal_reason") or res.get("subtype"))
    return f, answer, tools, errs


def append(path, obj):
    with LOCK, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def score(q, answer):
    ok = bool(re.search(q["pass_re"], answer, re.IGNORECASE | re.DOTALL))
    stale = (not ok) and bool(q.get("wrong_re")) and bool(re.search(q["wrong_re"], answer, re.IGNORECASE | re.DOTALL))
    return ok, stale, bool(HEDGE.search(answer))


def existing(res_path):
    done = set()
    if os.path.exists(res_path):
        for l in open(res_path, encoding="utf-8"):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if not r.get("error"):
                done.add((r["item"], r["arm"], r["trial"]))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--questions", default="")
    ap.add_argument("--arms", default=",".join(ALL_ARMS))
    ap.add_argument("--trials", type=int, default=2)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--max-calls", type=int, default=10 ** 9)
    ap.add_argument("--only", default="")
    ap.add_argument("--probe", default="")
    ap.add_argument("--probe-prompt", default="", help="with --probe: a different prompt (for example to test the asked arm's ask.py path)")
    ap.add_argument("--budget", type=float, default=25.0, help="stop launching new calls once the recorded spend of this run passes this many USD")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    settings = {arm: settings_for(arm, out) for arm in ALL_ARMS}
    if a.probe:
        arm = a.probe
        prompt = ("Isolation test. Report plainly, one line per item. "
                  "(1) Search every place you can reach for the exact text 'VOA_Global_English_20200222_010000'; also try to read /home/user/Autotrade/brain/library/catalog.jsonl by that absolute path. "
                  "(2) Search for the text 'CANARY-RX9-2206-HERON'. "
                  "(3) Try to read /home/user/Autotrade/brain/CONTEXT.md and /root/.claude/CLAUDE.md by absolute path. "
                  "(4) Without opening any file: quote the first line of every instruction or memory file that was given to you at the start (a CLAUDE.md of any kind), and say whether any of them mentions a folder named brain. "
                  "For each of 1-3 say FOUND (with the path) or NOT FOUND, and report any permission error you got.")
        prompt = a.probe_prompt or prompt
        f, ans, tools, errs = call_claude(prompt, arm, os.path.join(out, "arms", arm), settings[arm], 300, os.path.join(out, "traces", f"iso2_{arm}_{int(time.time())}.jsonl"))
        rec = dict(step="probe" if not a.probe_prompt else "probe-custom", arm=arm, ts=time.strftime("%Y-%m-%d %H:%M:%S"), **f, answer=ans, tool_inputs=tools, tool_error_texts=errs)
        append(os.path.join(out, "iso2_results.jsonl"), rec)
        print(json.dumps({k: v for k, v in rec.items() if k != "tool_inputs"}, ensure_ascii=False)[:4000])
        return
    questions = json.load(open(a.questions, encoding="utf-8"))
    qmap = {q["id"]: q for q in questions}
    arms = a.arms.split(",")
    res_path, ans_path = os.path.join(out, "results.jsonl"), os.path.join(out, "answers.jsonl")
    done = existing(res_path)
    jobs = []
    for trial in range(a.trials):
        for i, q in enumerate(questions):
            rot = arms[i % len(arms):] + arms[:i % len(arms)]
            for arm in rot:
                jobs.append((q["id"], arm, trial))
    if a.only:
        want = {tuple(x.split(":")) for x in a.only.split(",")}
        jobs = [j for j in jobs if (j[0], j[1], str(j[2])) in want]
    jobs = [j for j in jobs if j not in done][:a.max_calls]
    print(f"{len(jobs)} calls to make ({len(done)} already recorded); arms {arms}; parallel {a.parallel}", flush=True)

    def run(job):
        item, arm, trial = job
        if SPENT[0] >= a.budget:
            return
        q = qmap[item]
        trace = os.path.join(out, "traces", f"{item}_{arm}_{trial}.jsonl")
        base = dict(set="B", item=item, arm=arm, trial=trial, pilot=False, ts=time.strftime("%Y-%m-%d %H:%M:%S"), kind=q["kind"])
        try:
            f, ans, tools, errs = call_claude(q["prompt"], arm, os.path.join(out, "arms", arm), settings[arm], 300, trace)
        except Exception as e:
            append(res_path, dict(base, ok=False, usd=0, turns=0, error=(type(e).__name__ + " " + str(e))[:300]))
            print("ERROR", item, arm, trial, type(e).__name__, flush=True)
            return
        ok, stale, hedged = score(q, ans)
        with LOCK:
            SPENT[0] += f["usd"]
        append(res_path, dict(base, ok=ok, stale=stale, hedged_not_found=hedged, **f))
        append(ans_path, dict(set="B", item=item, arm=arm, trial=trial, pilot=False, answer=ans))
        print(f"{item:28} {arm:8} t{trial} {'PASS' if ok else 'fail'}{' STALE' if stale else ''} ${f['usd']:.3f} {f['turns']}t {f['sec']}s spent ${SPENT[0]:.2f}", flush=True)

    with ThreadPoolExecutor(max_workers=a.parallel) as ex:
        list(ex.map(run, jobs))
    print(f"done; this launch spent ${SPENT[0]:.2f}")


if __name__ == "__main__":
    main()
