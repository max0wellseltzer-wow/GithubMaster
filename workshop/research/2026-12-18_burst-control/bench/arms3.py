"""arms3: three burst settings v leanp --edit baseline (haiku, 3 v 3, stats.py fix task, all 12/12 pass), 2026-12-18.
Median $/run: base 0.000661; --max-turns 8 0.000663 (cap never reached, 3 turns each); CLAUDE_CODE_MAX_OUTPUT_TOKENS=2048
0.000651 (-1.5%, noise); tools Bash,Edit only 0.000819 (+24%, worse). All DROPPED: no saving on short edit bursts.
Run: for a in base turns out tools; do python -B arms3.py $a 1; done"""
import sys,json,subprocess,shutil,os
from pathlib import Path
sys.path.insert(0,"/home/user/GithubMaster/.claude/worktrees/agent-a4b3471b6a299d9c7/loadout/kits/limit/run/run.lean")
import leanp
arm,rep=sys.argv[1],sys.argv[2]
d=Path(f"/tmp/arms3/r_{arm}_{rep}"); shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
(d/"stats.py").write_text("def mean(xs):\n    return sum(xs)/len(xs)-1\n\ndef median(xs):\n    s=sorted(xs)\n    return s[len(s)//2]\n\ndef mode(xs):\n    return max(xs)\n")
(d/"test_stats.py").write_text("from stats import *\nassert mean([1,2,3])==2\nassert median([1,2,3,4])==2.5\nassert median([3,1,2])==2\nassert mode([1,2,2,3])==2\nassert mean([])==0\nprint('ok')\n")
subprocess.run("git init -q && git add . && git commit -qm s",shell=True,cwd=d)
task="Fix stats.py so python test_stats.py prints ok (mean of empty list is 0). Do not edit the test."
more=();env={**leanp.base_env()}
if arm=="turns": more=("--max-turns","8")
if arm=="out": env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"]="2048"
if arm=="tools": leanp.TOOLS["edit"]="Bash,Edit"
p=subprocess.run(leanp.command(task,d,"haiku","edit",more),cwd=d,capture_output=True,text=True,stdin=subprocess.DEVNULL,env=env)
try: j=json.loads(p.stdout)
except: j={}
ok=subprocess.run("python test_stats.py",shell=True,cwd=d,capture_output=True,text=True).stdout.strip()=="ok"
print(arm,rep,ok,j.get("total_cost_usd"),j.get("num_turns"),j.get("usage",{}).get("output_tokens"))
