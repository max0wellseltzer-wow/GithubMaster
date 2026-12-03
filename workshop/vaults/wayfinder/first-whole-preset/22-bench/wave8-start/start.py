"""Start size of a session in GithubMaster under 3 listing settings, 3 reps each (haiku, reply OK)."""
import json, subprocess, sys, concurrent.futures as cf, os
ARMS = {"default": {}, "frac0": {"skillListingBudgetFraction": 0}, "denySkill": {"permissions": {"deny": ["Skill"]}}}
def one(arm, i):
    out = f"{os.path.dirname(__file__)}/{arm}.{i}.jsonl"
    if os.path.exists(out): return
    cmd = ["claude", "-p", "Reply with only: OK", "--model", "haiku", "--output-format", "stream-json", "--verbose",
           "--max-turns", "1"] + (["--settings", json.dumps(ARMS[arm])] if ARMS[arm] else [])
    try: p = subprocess.run(cmd, cwd="/home/user/GithubMaster", capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900); o = p.stdout
    except subprocess.TimeoutExpired as e: o = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    open(out, "w").write(o)
with cf.ThreadPoolExecutor(9) as ex: list(ex.map(lambda j: one(*j), [(a, i) for i in range(3) for a in ARMS]))
for a in ARMS:
    for i in range(3):
        f = f"{os.path.dirname(__file__)}/{a}.{i}.jsonl"; init = res = None
        for l in open(f):
            try: d = json.loads(l)
            except ValueError: continue
            if d.get("type") == "system" and d.get("subtype") == "init": init = d
            if d.get("type") == "assistant" and res is None: res = d["message"]["usage"]
        u = res or {}; start = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        sl = (init or {}).get("slash_commands", [])
        print(a, i, "start", start, "sutra" , any("sutra" in s for s in sl), "longrun", any("longrun" in s for s in sl), "slash", len(sl))
