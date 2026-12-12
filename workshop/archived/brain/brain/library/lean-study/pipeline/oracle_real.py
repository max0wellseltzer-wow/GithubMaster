"""oracle_real.py: for every task in bench_real, run its own verifier on (a) the prepared tree (must be False) and (b) the tree plus the commit's real
source files (must be True); also check where the project's modules were imported from. Writes ../real_trees/ORACLE.md."""
import json, os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from bench_real import TASKS, TREES
rows = []
for n, (setup, prompt, verify) in TASKS.items():
    m = json.load(open(os.path.join(TREES, n, "meta.json")))
    d = tempfile.mkdtemp(prefix=f"oracle_{n}_"); setup(d)
    t0 = time.time(); a = verify(d); ta = time.time() - t0
    shutil.copytree(os.path.join(TREES, n, "solution"), d, dirs_exist_ok=True)
    t0 = time.time(); b = verify(d); tb = time.time() - t0
    p = subprocess.run([sys.executable, os.path.join(HERE, "real_runner.py"), d, *m["tests"]], cwd=d, env={**os.environ, "PYTHONPATH": d}, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    imp = [l for l in p.stdout.splitlines() if l.startswith("IMPORTCHECK")][-1:]
    inside = bool(imp) and imp[0].split()[1] == "ok" and d.lower().replace("\\", "\\\\") in imp[0].lower()
    rows.append((n, m["prefix"].strip("/") or m["repo"], m["commit"], m["tests"][0], len(m["src"]), a, b, f"{ta:.0f}s/{tb:.0f}s", inside))
    print(rows[-1], flush=True)
    shutil.rmtree(d, ignore_errors=True)
L = ["| task | project | commit | test file | src files | (a) parent+tests: verify | (b) +real source: verify | secs a/b | imports from temp copy | oracle |", "|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    ok = (not r[5]) and r[6] and r[8]
    L.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {'FAIL' if not r[5] else 'PASS(bad)'} | {'PASS' if r[6] else 'FAIL(bad)'} | {r[7]} | {r[8]} | {'OK' if ok else 'DROP'} |")
open(os.path.join(TREES, "ORACLE.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
