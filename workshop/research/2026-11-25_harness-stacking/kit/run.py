"""Token experiment runner: one fixed task, many stacks, real claude -p sessions.
usage: python3 run.py OUT.jsonl REPS MODEL ARM [ARM...]   (ARM 'all' = every arm)"""
import json, os, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "..", "fixtures", os.environ.get("FIXTURE", "task1-cart"))
GHM_CLAUDE = os.environ.get("GHM_CLAUDE", "/home/user/.claude")   # a workspace .claude that lean-long was applied to
TASK = os.environ.get("TASK") or "Tests in tests/ fail. Find the bug in shop/ and fix it so `python -m pytest -q` passes. Do not edit tests."

MAP = os.environ.get("MAP") or """# shop
Files: shop/cart.py (Cart: add/subtotal/discount/total), shop/tax.py (RATES, tax_for), shop/money.py (round_cents).
tests/test_cart.py. Test: `python -m pytest -q`. data/ and logs/ are big and irrelevant: never read them.
"""
TERSE = "Be terse. No narration, no recap. Fewest tool calls possible: batch independent reads in one turn, one edit, verify once, stop."
TINY_SYS = ("You are a coding agent. Use tools to do the task. Be terse: no narration. "
            "Fewest tool calls: batch reads, one edit, verify once, then stop with a one-line result.")
SUTRA = "Reply style: Panini-terse English, drop articles/filler, keep facts. Output at most 2 lines at end."
DENY_BIG = {"permissions": {"deny": ["Read(./data/**)", "Read(./logs/**)", "Bash(cat data*)", "Bash(cat logs*)"]}}

# each layer: dict(args=[], env={}, settings={}, claudemd=str, append=str, ghm=bool)
L = {
    "ghm":      dict(ghm=True),
    "tools3":   dict(args=["--tools", "Read,Edit,Bash"]),
    "tools2":   dict(args=["--tools", "Edit,Bash"]),
    "toolsbash":dict(args=["--tools", "Bash"]),
    "noslash":  dict(args=["--disable-slash-commands"]),
    "nomcp":    dict(args=["--strict-mcp-config"]),
    "nodyn":    dict(args=["--exclude-dynamic-system-prompt-sections"]),
    "tinysys":  dict(args=["--system-prompt", TINY_SYS]),
    "efflow":   dict(args=["--effort", "low"]),
    "terse":    dict(append=TERSE),
    "sutra":    dict(append=SUTRA),
    "map":      dict(claudemd=MAP),
    "denybig":  dict(settings=DENY_BIG),
    "bashcap":  dict(env={"BASH_MAX_OUTPUT_LENGTH": "2000"}),
    "readcap":  dict(env={"CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "2000"}),
    "nothink":  dict(env={"MAX_THINKING_TOKENS": "0"}),
    "nosrc":    dict(args=["--setting-sources", "project,local"]),
    "safe":     dict(args=["--safe-mode"]),
    "prefetch": dict(settings={"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python3 -B " + os.path.join(HERE, "hooks/prefetch.py")}]}]}}),
    "onebash":  dict(append="Do the whole task in at most 2 tool calls: one Bash that prints all needed files, one Bash that patches (python heredoc) and runs the tests."),
    "readonly-hint": dict(append="Read only files the failing tests import. Never list or read data, logs, docs."),
    "sonnet":   dict(args=["--model", "sonnet"]),
    **{f"drop-{k}": dict(drop=[k]) for k in ["rtk", "trim_pointer", "fractal", "state_packet", "cache_keep", "compact_keep", "subagent_start"]},
    "drop-hooks": dict(drop=[""]),
    "envonly":  dict(drop=[""], dropperm=True),
    **{k: dict(settings=json.load(open(os.path.join(HERE, k + ".json")))) for k in ["denyA", "denyB", "denyC", "denyD", "sk0003"]},
    "rtkfix":   dict(env={"XDG_CONFIG_HOME": os.path.join(HERE, "xdg")}),   # xdg/rtk/config.toml: see README
    "concise-off": dict(settings={"outputStyle": "default"}),
}
ARMS = {
    # clean slate
    "plain": [], "c-tinysys": ["tinysys"], "c-tools3": ["tools3"], "c-map": ["map"],
    "c-safe": ["safe"], "c-efflow": ["efflow"],
    # GithubMaster best + one layer
    "ghm": ["ghm"],
    **{f"ghm+{k}": ["ghm", k] for k in L if k not in ("ghm",)},
    # crosses
    "x-map+deny": ["ghm", "map", "denybig"],
    "x-tools3+noslash+nomcp": ["ghm", "tools3", "noslash", "nomcp"],
    "x-tinysys+tools3": ["ghm", "tinysys", "tools3"],
    "x-terse+map": ["ghm", "terse", "map"],
    "x-efflow+terse": ["ghm", "efflow", "terse"],
    "x-start-cut": ["ghm", "tools3", "noslash", "nomcp", "nodyn"],
    "x-all-soft": ["ghm", "terse", "map", "denybig", "bashcap", "readcap"],
    "x-mega": ["ghm", "tinysys", "tools3", "noslash", "nomcp", "map", "denybig", "efflow", "bashcap"],
    "x-mega-bash": ["ghm", "tinysys", "toolsbash", "noslash", "nomcp", "map", "efflow"],
    "w2-prefetch": ["ghm", "prefetch"],
    "w2-prefetch+mega": ["ghm", "prefetch", "tinysys", "tools3", "noslash", "nomcp", "efflow"],
    "w2-onebash+mega": ["ghm", "onebash", "tinysys", "toolsbash", "noslash", "nomcp", "efflow"],
    "w2-prefetch+onebash+mega": ["ghm", "prefetch", "onebash", "tinysys", "toolsbash", "noslash", "nomcp", "efflow"],
    "w2-hint+mega": ["ghm", "readonly-hint", "tinysys", "tools3", "noslash", "nomcp", "efflow"],
    "w2-c-prefetch+onebash": ["prefetch", "onebash", "tinysys", "toolsbash", "noslash", "nomcp", "efflow"],
    "w2-ghm+onebash": ["ghm", "onebash"],
    "w2-ghm+hint": ["ghm", "readonly-hint"],
    **{f"w3-ghm-{k}": ["ghm", k] for k in ["drop-rtk", "drop-trim_pointer", "drop-fractal", "drop-state_packet", "drop-hooks", "envonly", "denyB", "denyC", "denyD", "sk0003", "concise-off"]},
    "w3-ghm+denyC+prefetch": ["ghm", "denyC", "prefetch"],
    "w3-ghm+denyC+terse": ["ghm", "denyC", "terse"],
    "w3-ghm+denyC+drop-hooks": ["ghm", "denyC", "drop-hooks"],
    "w3-ghm+denyC+efflow": ["ghm", "denyC", "efflow"],
    "w3-ghm+denyC+map": ["ghm", "denyC", "map"],
    "w3-c-denyC": ["denyC"],
    "w3-c-denyC+prefetch": ["denyC", "prefetch"],
    "w3-c-denyC+prefetch+onebash": ["denyC", "prefetch", "onebash"],
    "v2": ["ghm", "drop-rtk", "denyC"],
    "v2+prefetch": ["ghm", "drop-rtk", "denyC", "prefetch"],
    "v2+prefetch+onebash": ["ghm", "drop-rtk", "denyC", "prefetch", "onebash"],
    "v2+efflow": ["ghm", "drop-rtk", "denyC", "efflow"],
    "v2+hint": ["ghm", "drop-rtk", "denyC", "readonly-hint"],
    "v2+sk0003": ["ghm", "drop-rtk", "denyA", "sk0003"],
    "v2-allhooks": ["ghm", "drop-hooks", "denyC"],
    "w4-ghm+rtkfix": ["ghm", "rtkfix"],
    "w4-ghm+rtkfix+denyC": ["ghm", "rtkfix", "denyC"],
    "w4-ghm+rtkfix+denyC+prefetch": ["ghm", "rtkfix", "denyC", "prefetch"],
    "w4-ghm+rtkfix+denyC+prefetch+onebash": ["ghm", "rtkfix", "denyC", "prefetch", "onebash"],
    "w4-ghm+rtkfix+denyC+hint+efflow": ["ghm", "rtkfix", "denyC", "readonly-hint", "efflow"],
    "x-c-mega": ["tinysys", "tools3", "noslash", "nomcp", "map", "denybig", "efflow"],
}

def build(arm):
    d = tempfile.mkdtemp(prefix="arm-", dir=os.environ.get("RUNS_DIR", "/tmp/ghm-runs"))
    w = os.path.join(d, "w"); shutil.copytree(FIX, w)
    args, env, settings, md, app = [], {}, {}, "", []
    for k in ARMS[arm]:
        x = L[k]
        if x.get("ghm"):
            os.makedirs(os.path.join(w, ".claude"), exist_ok=True)
            shutil.copytree(os.path.join(GHM_CLAUDE, "hooks"), os.path.join(w, ".claude/hooks"))
            s = json.load(open(os.path.join(GHM_CLAUDE, "settings.local.json")))
            ss = s["hooks"]["SessionStart"]  # drop hooks tied to the GithubMaster checkout
            s["hooks"]["SessionStart"] = [h for h in ss if "readyGHM" not in h["hooks"][0]["command"]
                                          and "graph_fresh" not in h["hooks"][0]["command"]]
            settings = merge(settings, s)
        args += x.get("args", []); env.update(x.get("env", {}))
        settings = merge(settings, x.get("settings", {}))
        md += x.get("claudemd", ""); app += [x["append"]] if x.get("append") else []
    for k in ARMS[arm]:
        for sub in L[k].get("drop", []):
            for ev in list(settings.get("hooks", {})):
                settings["hooks"][ev] = [h for h in settings["hooks"][ev] if sub not in h["hooks"][0]["command"] or "prefetch" in h["hooks"][0]["command"]]
        if L[k].get("dropperm"): settings.pop("permissions", None)
    if settings:
        os.makedirs(os.path.join(w, ".claude"), exist_ok=True)
        json.dump(settings, open(os.path.join(w, ".claude/settings.local.json"), "w"))
    if md: open(os.path.join(w, "CLAUDE.md"), "w").write(md)
    if app: args += ["--append-system-prompt", " ".join(app)]
    return w, args, env

def merge(a, b):
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict): out[k] = merge(out[k], v)
        elif isinstance(v, list) and isinstance(out.get(k), list): out[k] = out[k] + v
        else: out[k] = v
    return out

def one(arm, model, rep):
    w, args, env = build(arm)
    e = dict(os.environ, **env)
    cmd = ["claude", "-p", TASK, "--model", model, "--output-format", "json",
           "--dangerously-skip-permissions", "--no-session-persistence"] + args
    t = time.time()
    try:
        p = subprocess.run(cmd, cwd=w, env=e, capture_output=True, text=True, timeout=400)
        d = json.loads(p.stdout)
    except Exception as ex:
        return dict(arm=arm, rep=rep, model=model, error=str(ex)[:200])
    ok = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=w, capture_output=True).returncode == 0
    tests_untouched = all(open(os.path.join(w, "tests", f)).read() == open(os.path.join(FIX, "tests", f)).read()
                          for f in os.listdir(os.path.join(FIX, "tests")) if f.endswith(".py"))
    u = d.get("usage", {})
    inp, cw, cr, out = (u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    return dict(arm=arm, rep=rep, model=model, pass_=ok and tests_untouched, cost=d.get("total_cost_usd"),
                turns=d.get("num_turns"), inp=inp, cw=cw, cr=cr, out=out, ctx=inp + cw + cr,
                secs=round(time.time() - t, 1), err=d.get("is_error"))

if __name__ == "__main__":
    outf, reps, model, arms = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    if arms == ["all"]: arms = list(ARMS)
    os.makedirs(os.environ.get("RUNS_DIR", "/tmp/ghm-runs"), exist_ok=True)
    jobs = [(a, model, r) for r in range(reps) for a in arms]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "8"))) as ex, open(outf, "a") as f:
        for res in ex.map(lambda j: one(*j), jobs):
            f.write(json.dumps(res) + "\n"); f.flush()
            print(res.get("arm"), res.get("pass_"), res.get("cost"), res.get("ctx"), res.get("error", ""), flush=True)
