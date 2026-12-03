"""The long job as ONE process (like an interactive chat): 8 user messages over stream-json stdin, each sent after
the previous turn's result. python stream.py RUNS arm,...   rows -> runs2/"""
import json, os, shutil, subprocess, sys, time, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import long as L
HEAVY = ["Run `git log --stat -40` and say in one line which file changed most often.",
         "Run `grep -rn import loadout --include=*.py` and say in one line how many lines it printed.",
         "Run `cat loadout/settings_merge.py` and list its top-level function names on one line.",
         "Run `python -B workshop/bench/benchGHM.py --selftests` and say in one line how many selftests failed."]
if os.environ.get("HEAVY"):            # the same job with four big-output turns between its steps
    T = L.TURNS; L.TURNS = [T[0], HEAVY[0], T[1], T[2], HEAVY[1], T[3], T[4], HEAVY[2], T[5], T[6], HEAVY[3], T[7]]
R2 = L.S / os.environ.get("RUNDIR", "runs3" if os.environ.get("HEAVY") else "runs2"); R2.mkdir(exist_ok=True)


def session(name, i, model="haiku"):
    tag = f"{name}.{i}".replace("/", "~"); out = R2 / f"{tag}.json"
    if out.exists(): return json.loads(out.read_text())
    top = Path(f"/tmp/w10s{'h' if os.environ.get('HEAVY') else ''}/{tag}"); shutil.rmtree(top, ignore_errors=True); top.parent.mkdir(exist_ok=True); d = L.clone(top)
    if name.startswith("minus_"):                           # the as-is session less one group of hooks
        f = d / ".claude" / "settings.json"; st = json.loads(f.read_text())
        ev, _, word = name[6:].partition(":")
        st["hooks"][ev] = [{**g, "hooks": [h for h in g["hooks"] if not (word and word in h["command"])]}
                           for g in st["hooks"].get(ev, [])] if word else []
        st["hooks"][ev] = [g for g in st["hooks"][ev] if g["hooks"]]
        f.write_text(json.dumps(st, indent=2))
        flags = L.arm("asis", d)
    else:
        flags = L.arm(name, d)
    if name == "leanp":                                     # leanp's flags carry --output-format json: stream instead
        k = flags.index("--output-format"); flags = flags[:k] + flags[k + 2:]
    cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"] + \
          ([] if "--model" in flags else ["--model", model]) + flags
    p = subprocess.Popen(cmd, cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                         env={**os.environ, **L.ENV})
    turns, t0, err = [], time.time(), None
    for k, ask in enumerate(L.TURNS, 1):
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": ask}}) + "\n"); p.stdin.flush()
        res, start = None, time.time()
        while res is None:
            line = p.stdout.readline()
            if not line: err = "eof"; break
            try: e = json.loads(line)
            except ValueError: continue
            if e.get("type") == "result": res = e
            if time.time() - start > 900: err = "timeout"; break
        if res is None: break
        u = res.get("usage", {})
        turns.append({"k": k, "usd": res.get("total_cost_usd"), "turns": res.get("num_turns"), "in": u.get("input_tokens"),
                      "read": u.get("cache_read_input_tokens"), "write": u.get("cache_creation_input_tokens"),
                      "out": u.get("output_tokens"), "said": (res.get("result") or "")[:200]})
    p.stdin.close()
    try: p.wait(timeout=600)
    except subprocess.TimeoutExpired: p.kill()
    g = subprocess.run([sys.executable, str(L.S / "hidden.py"), str(d)], capture_output=True, text=True).stdout.strip()
    row = {"arm": name, "i": i, "turns": turns, "secs": round(time.time() - t0), "grade": g[-400:], "err": err}
    out.write_text(json.dumps(row)); return row


if __name__ == "__main__":
    n = int(sys.argv[1]); arms = sys.argv[2].split(",")
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as ex:
        for r in ex.map(lambda j: session(*j), [(a, i) for i in range(n) for a in arms]):
            print(r["arm"], r["i"], r["grade"].splitlines()[-1] if r["grade"] else "?", [t["usd"] for t in r["turns"]], r["err"], flush=True)
