"""6-step session on a copy of GithubMaster itself (~640 files), each step graded by a hidden check.
usage: python3 run_big.py OUT.jsonl REPS MODEL DIR...   (DIR = a prepared copy, e.g. big-ll)"""
import json, os, shutil, subprocess, sys, tempfile, time, uuid, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [
 "In this repo, find the function that imports another piece's install.py by its path. Give it a keyword-only argument `name: str = ''`: when given, the loaded module is also registered under that name in sys.modules. Change nothing else.",
 "Question, no code change: how many bytes may one card of the fractal card index hold at most? Answer with the number.",
 "The rtk guard keeps a list of commands rtk must leave raw. Add `uv run pytest` to that list.",
 "Question, no code change: which preset file names the piece tools.core? Answer with the preset's name.",
 "Add a function count_hooks(repo) to the module that has merge() for repo settings. It returns how many hook commands repo/.claude/settings.json holds (0 when the file is missing).",
 "Rename the helper name_in_readme to list_in_readme everywhere: its definition and every caller. Keep the selftests of the pieces that call it passing.",
]
PRE = "import sys,json,tempfile,pathlib;sys.path.insert(0,'loadout')\n"
GRADE = [
 PRE + "import settings_merge as s\nm=s.piece(pathlib.Path('loadout/kits/tools/tools.lean/install.py').resolve(),name='zzlean')\nassert sys.modules['zzlean'] is m",
 "ANS:1200",
 "import re,ast;t=open('loadout/kits/rtk/rtk.base/rtk_guard.py').read();m=re.search(r'^RAW = (\\[.*?\\])',t,re.M|re.S);assert 'uv run pytest' in ast.literal_eval(m.group(1))",
 "ANS:lean-long",
 PRE + "import settings_merge as s\nd=pathlib.Path(tempfile.mkdtemp());assert s.count_hooks(d)==0\n(d/'.claude').mkdir();(d/'.claude/settings.json').write_text(json.dumps({'hooks':{'Stop':[{'hooks':[{'type':'command','command':'a'},{'type':'command','command':'b'}]}],'SessionStart':[{'hooks':[{'type':'command','command':'c'}]}]}}))\nassert s.count_hooks(d)==3",
 "import glob,subprocess,sys\nassert not any('name_in_readme' in open(f).read() for f in glob.glob('loadout/**/*.py',recursive=True)+glob.glob('workshop/**/*.py',recursive=True))\nfor p in ['loadout/kits/trim/trim.checkline/install.py','loadout/kits/ledger/ledger.record/install.py']:\n  assert subprocess.run([sys.executable,'-B',p,'--selftest'],capture_output=True).returncode==0, p",
]
def one(src, model, rep):
    d = tempfile.mkdtemp(prefix="big-", dir=os.path.join(HERE, "runs")); w = os.path.join(d, "w")
    shutil.copytree(os.path.join(HERE, src), w, symlinks=True); x = os.path.join(d, "xdg"); os.makedirs(x)
    e = dict(os.environ, XDG_CONFIG_HOME=x); sid = str(uuid.uuid4())
    tot = dict(inp=0, cw=0, cr=0, out=0, turns=0); per = []; per_step = []; t0 = time.time()
    for i, step in enumerate(STEPS):
        cmd = ["claude", "-p", step, "--model", model, "--output-format", "json", "--dangerously-skip-permissions"]
        cmd += ["--session-id", sid] if i == 0 else ["--resume", sid]
        try:
            p = subprocess.run(cmd, cwd=w, env=e, capture_output=True, text=True, timeout=900); r = json.loads(p.stdout)
        except Exception as ex:
            return dict(arm=src, rep=rep, model=model, error=f"step{i}: {str(ex)[:150]}")
        u = r.get("usage", {})
        for k, uk in [("inp", "input_tokens"), ("cw", "cache_creation_input_tokens"), ("cr", "cache_read_input_tokens"), ("out", "output_tokens")]:
            tot[k] += u.get(uk, 0)
        tot["turns"] += r.get("num_turns") or 0
        per_step.append(dict(cw=u.get("cache_creation_input_tokens", 0), cr=u.get("cache_read_input_tokens", 0), cost=r.get("total_cost_usd"), turns=r.get("num_turns")))
        g = GRADE[i]
        ok = g[4:] in (r.get("result") or "") if g.startswith("ANS:") else subprocess.run([sys.executable, "-B", "-c", g], cwd=w, capture_output=True, timeout=300).returncode == 0
        per.append(int(ok))
    return dict(arm=src, rep=rep, model=model, steps=per, pass_=sum(per) == 6, ctx=tot["inp"] + tot["cw"] + tot["cr"],
                cost=per_step[-1]["cost"], secs=round(time.time() - t0), per_step=per_step, **tot)
if __name__ == "__main__":
    outf, reps, model, dirs = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    jobs = [(a, model, r) for r in range(reps) for a in dirs]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "6"))) as ex, open(outf, "a") as f:
        for res in ex.map(lambda j: one(*j), jobs):
            f.write(json.dumps(res) + "\n"); f.flush(); print(res.get("arm"), res.get("model"), res.get("steps"), res.get("ctx"), round(res.get("cost") or 0, 3), res.get("secs"), res.get("error", ""), flush=True)
