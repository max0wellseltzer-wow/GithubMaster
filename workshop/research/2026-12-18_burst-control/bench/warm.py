# Setting 34 probe: 4 parallel leanp runs (haiku), cold v one warm call first. 2 repeats, identical:
# cold $0.00079 create 5776 read 6088; warm $0.00099 create 7211 read 7610. Warming DROPPED (+25%).
# Run from the repo root: python -B workshop/research/2026-12-18_burst-control/bench/warm.py cold|warm
import sys, json, subprocess, concurrent.futures as cf
sys.path.insert(0, "loadout/kits/limit/run/run.lean")
import leanp
from pathlib import Path
repo = Path(".").resolve()
def go(task):
    p = subprocess.run(leanp.command(task, repo, "haiku", "bash", ("--max-turns","1")), cwd=repo, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=leanp.base_env())
    d = json.loads(p.stdout); u = d.get("usage", {})
    return d.get("total_cost_usd", 0), u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0)
tasks = [f"Reply with the number {i*7} and nothing else." for i in range(4)]
mode = sys.argv[1]; tot = [0, 0, 0]
if mode == "warm":
    r = go("Reply OK."); tot = list(r)
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(go, tasks):
        tot = [a + b for a, b in zip(tot, r)]
print(mode, "usd=%.5f create=%d read=%d" % tuple(tot))
