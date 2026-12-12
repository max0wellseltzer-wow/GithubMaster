"""6-step session on a folder GHM's own installer prepared. usage: run_real.py OUT REPS MODEL DIR..."""
import json, os, shutil, sys, tempfile, concurrent.futures as cf
import run_long as RL
HERE = os.path.dirname(os.path.abspath(__file__))
def build_real(src):
    d = tempfile.mkdtemp(prefix="real-", dir=os.environ.get("RUNS_DIR", "/tmp/ghm-runs")); w = os.path.join(d, "w")
    shutil.copytree(os.path.join(HERE, src), w, symlinks=True)
    x = os.path.join(d, "xdg"); os.makedirs(x)
    return w, [], {"XDG_CONFIG_HOME": x}
RL.run.build = build_real
if __name__ == "__main__":
    outf, reps, model, dirs = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    jobs = [(a, model, r) for r in range(reps) for a in dirs]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "6"))) as ex, open(outf, "a") as f:
        for res in ex.map(lambda j: RL.one(*j), jobs):
            f.write(json.dumps(res) + "\n"); f.flush(); print(res.get("arm"), res.get("model"), res.get("steps"), res.get("ctx"), round(res.get("cost", 0), 3), res.get("error", ""), flush=True)
