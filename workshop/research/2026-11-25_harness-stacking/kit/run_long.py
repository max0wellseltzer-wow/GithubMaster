"""Long-session experiment: 6 steps in ONE session (--resume), graded by hidden checks.
usage: python3 run_long.py OUT.jsonl REPS MODEL ARM..."""
import json, os, subprocess, sys, time, uuid, concurrent.futures as cf
os.environ["FIXTURE"] = "task2-inventory"
import run
run.L.update({k: dict(settings=json.load(open(os.path.join(run.HERE, k + ".json")))) for k in ["denyCA", "denyG", "denyW"]})
run.L["autocomp"] = dict(args=["--autocompact", "100000"])
run.L["onlyrtk"] = dict(drop=["fractal", "state_packet", "trim_pointer", "cache_keep", "compact_keep", "subagent_start"])
run.L["onlytrim"] = dict(drop=["rtk", "fractal", "state_packet", "cache_keep", "compact_keep", "subagent_start"])
STEPS = [
 "Tests in tests/ fail. Find the bugs in inv/ and fix them so `python -m pytest -q` passes. Do not edit tests.",
 "Add a method Ledger.transfer(sku, qty, other, unit='each') in inv/stock.py that ships from this ledger and receives into the other ledger. Add a test for it in tests/test_transfer.py. Keep all tests passing.",
 "Add a new unit 'pallet' equal to 480 each.",
 "Question, no code change: how many functions in inv/report.py exist in total? Answer with the number.",
 "Add Ledger.total_value() that returns the summed value of every sku in the ledger.",
 "Rename the function unit_cost to cost_of everywhere in the codebase (definition and every caller). Keep tests passing.",
]
GRADE = [
 "import subprocess,sys; sys.exit(subprocess.run([sys.executable,'-m','pytest','-q','tests/test_stock.py']).returncode)",
 "from inv.stock import Ledger\na=Ledger();b=Ledger();a.receive('bolt',10);a.transfer('bolt',4,b)\nassert a.lines['bolt']==6 and b.lines['bolt']==4",
 "from inv.units import to_each\nassert to_each(2,'pallet')==960",
 None,
 "from inv.stock import Ledger\na=Ledger();a.receive('gear',1,'case');a.receive('bolt',4)\nassert abs(a.total_value()-97.0)<1e-9",
 "import subprocess,glob\nfrom inv.pricing import cost_of\nassert not any('unit_cost' in open(f).read() for f in glob.glob('inv/*.py'))\nimport sys; sys.exit(subprocess.run([sys.executable,'-m','pytest','-q']).returncode)",
]
for a in ["ghm", "ghm+rtkfix", "ghm+rtkfix+denyC", "ghm+rtkfix+denyCA", "ghm+rtkfix+denyG", "ghm+rtkfix+denyW",
          "ghm-hooks+denyC", "c-denyC", "plain", "ghm+rtkfix+denyC+prefetch", "ghm+rtkfix+denyC+terse",
          "ghm+rtkfix+denyC+efflow", "ghm+rtkfix+denyC+efflow+terse", "ghm+rtkfix+denyCA+efflow+terse",
          "ghm+rtkfix+denyG+efflow+terse", "ghm+rtkfix+denyC+terse", "ghm+rtkfix+denyCA+terse",
          "ghm+rtkfix+denyC+drop-fractal", "ghm+rtkfix+denyC+drop-state_packet", "ghm+rtkfix+denyC+drop-trim_pointer",
          "ghm+denyC+drop-rtk", "ghm+rtkfix+denyC+drop-cache_keep", "ghm+rtkfix+denyC+drop-compact_keep",
          "ghm+rtkfix+denyC+drop-subagent_start", "ghm+rtkfix+denyC+onlyrtk", "ghm+denyC+onlytrim",
          "ghm-hooks+denyC+efflow", "ghm-hooks+denyC+efflow+terse", "ghm+rtkfix+denyC+onlyrtk+efflow", "ghm+rtkfix+denyCA+prefetch", "ghm+rtkfix+denyG+prefetch"]:
    run.ARMS["L-" + a] = [x for x in a.replace("ghm-hooks", "ghm+drop-hooks").replace("c-", "").split("+") if x != "plain"]

def one(arm, model, rep):
    w, args, env = run.build(arm); e = dict(os.environ, **env); sid = str(uuid.uuid4())
    tot = dict(inp=0, cw=0, cr=0, out=0, cost=0.0, turns=0); per = []; per_step = []; t0 = time.time()
    for i, step in enumerate(STEPS):
        cmd = ["claude", "-p", step, "--model", model, "--output-format", "json", "--dangerously-skip-permissions"] + args
        cmd += ["--session-id", sid] if i == 0 else ["--resume", sid]
        try:
            p = subprocess.run(cmd, cwd=w, env=e, capture_output=True, text=True, timeout=600); d = json.loads(p.stdout)
        except Exception as ex:
            return dict(arm=arm, rep=rep, model=model, error=f"step{i}: {str(ex)[:150]}")
        u = d.get("usage", {})
        for k, uk in [("inp", "input_tokens"), ("cw", "cache_creation_input_tokens"), ("cr", "cache_read_input_tokens"), ("out", "output_tokens")]:
            tot[k] += u.get(uk, 0)
        tot["cost"] += d.get("total_cost_usd") or 0; tot["turns"] += d.get("num_turns") or 0
        cc = u.get("cache_creation", {})
        per_step.append(dict(cw=u.get("cache_creation_input_tokens", 0), cr=u.get("cache_read_input_tokens", 0),
                             w1h=cc.get("ephemeral_1h_input_tokens", 0), w5m=cc.get("ephemeral_5m_input_tokens", 0),
                             out=u.get("output_tokens", 0), cost=d.get("total_cost_usd"), turns=d.get("num_turns"),
                             iters=[(i.get("cache_creation_input_tokens"), i.get("cache_read_input_tokens")) for i in u.get("iterations", [])]))
        if GRADE[i] is None: ok = "25" in (d.get("result") or "")
        else: ok = subprocess.run([sys.executable, "-c", GRADE[i]], cwd=w, capture_output=True).returncode == 0
        per.append(int(ok))
    tests_ok = all(open(os.path.join(w, "tests", f)).read() == open(os.path.join(run.FIX, "tests", f)).read() for f in ["test_stock.py"])
    tot["cost"] = per_step[-1]["cost"] if per_step else 0   # total_cost_usd is the running total of the conversation
    return dict(arm=arm, rep=rep, model=model, steps=per, pass_=sum(per) == 6 and tests_ok, ctx=tot["inp"] + tot["cw"] + tot["cr"],
                secs=round(time.time() - t0), per_step=per_step, **tot)

if __name__ == "__main__":
    outf, reps, model, arms = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    if arms == ["all"]: arms = [a for a in run.ARMS if a.startswith("L-")]
    jobs = [(a, model, r) for r in range(reps) for a in arms]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "8"))) as ex, open(outf, "a") as f:
        for res in ex.map(lambda j: one(*j), jobs):
            f.write(json.dumps(res) + "\n"); f.flush(); print(res.get("arm"), res.get("steps"), res.get("ctx"), res.get("error", ""), flush=True)
