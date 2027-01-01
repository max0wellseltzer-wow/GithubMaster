"""SWE-bench Verified, GHM presets as arms. Agent = Claude Code headless (benchGHM.exam_ask, same flags as every bench row),
grader = the official swebench harness in Docker. Usage: swe_arms.py select | run ARM [ARM...] | grade | report"""
import json, os, random, subprocess, sys, time, shutil
from pathlib import Path

GHM = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(GHM / "workshop" / "bench"))
import benchGHM  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); import hybrids  # noqa: E402

HERE = Path(__file__).resolve().parent
AWAY = Path(os.environ.get("SWE_DIR") or HERE)                 # where the throwaway clones, worktrees and bin/ go
CLONES, WORK = AWAY / "clones", AWAY / "work"
PLAN = HERE / os.environ.get("SWE_PLAN", "plan.json")          # pre-registered instances + arm order, written before any run
ROWS = HERE / "rows.jsonl"
MODEL = os.environ.get("SWE_MODEL", "sonnet")
SEED = 20261217
EXCLUDE = [":(exclude).claude", ":(exclude)CLAUDE.md", ":(exclude).mcp.json", ":(exclude)graphify-out",
           ":(exclude).githooks", ":(exclude)AGENTS.md", ":(exclude)scratch", ":(exclude).deck"]


def dataset():
    from datasets import load_dataset
    return load_dataset("SWE-bench/SWE-bench_Verified", split="test")


def image(iid):
    return f"swebench/sweb.eval.x86_64.{iid.replace('__', '_1776_')}:latest"


def select(n_hard=5, n_mid=5):
    ds = dataset()
    rnd = random.Random(SEED)
    pick = []
    for band, n in (("1-4 hours", n_hard), ("15 min - 1 hour", n_mid)):
        pool = sorted(r["instance_id"] for r in ds if r["difficulty"] == band)
        rnd.shuffle(pool)
        pick += [(i, band) for i in pool[:n]]
    PLAN.write_text(json.dumps({"seed": SEED, "model": MODEL, "instances": pick,
                                "written": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1))
    print(json.dumps(pick, indent=1))


def worktree(row, arm):
    repo = row["repo"]
    src = CLONES / repo.replace("/", "__")
    if not src.exists():
        CLONES.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{repo}.git", str(src)], check=True)
    wt = WORK / f"{row['instance_id']}__{arm}"
    if wt.exists():
        subprocess.run(["git", "-C", str(src), "worktree", "remove", "--force", str(wt)], check=False)
        shutil.rmtree(wt, ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(src), "worktree", "add", "-q", "--detach", str(wt), row["base_commit"]], check=True)
    return wt


def git(wt, *a, **k):
    return subprocess.run(["git", "-C", str(wt), "-c", "core.hooksPath=/dev/null", "-c", "user.name=swe",
                           "-c", "user.email=swe@example.invalid", *a], capture_output=True, text=True, **k)


def patch_of(wt, base):
    git(wt, "add", "-A", "-N", "--", ".", *EXCLUDE)
    return git(wt, "diff", base, "--", ".", *EXCLUDE).stdout


def tester(wt, row):
    """swe-test: the current diff applied inside the instance's prepared image, then the given command."""
    script = AWAY / "bin" / f"swe-test-{row['instance_id']}"
    script.parent.mkdir(exist_ok=True)
    script.write_text(f"""#!/bin/bash
# usage: {script} '<command>'   runs in /testbed with your current changes applied
cd "{wt}" || exit 2
base=$(cat "$(git rev-parse --absolute-git-dir)/ghm-base")
git add -A -N -- . {' '.join(repr(e) for e in EXCLUDE)} >/dev/null 2>&1
git diff "$base" -- . {' '.join(repr(e) for e in EXCLUDE)} > /tmp/swe-$$.diff
docker run --rm -i {image(row['instance_id'])} bash -lc 'cat > /tmp/p.diff; cd /testbed && (test ! -s /tmp/p.diff || git apply /tmp/p.diff) && source /opt/miniconda3/bin/activate && conda activate testbed && '"$1" < /tmp/swe-$$.diff 2>&1 | tail -c 12000
""")
    script.chmod(0o755)
    return script


def run(arms):
    plan = json.loads(PLAN.read_text())
    ds = {r["instance_id"]: r for r in dataset()}
    done = {(r["instance_id"], r["arm"]) for r in map(json.loads, ROWS.open())} if ROWS.exists() else set()
    rnd = random.Random(SEED + 1)
    for iid, band in plan["instances"]:
        row = ds[iid]
        subprocess.run(["docker", "pull", "-q", image(iid)], capture_output=True)
        order = list(arms)
        rnd.shuffle(order)                       # arm order randomized per instance (time-of-day / cache effects)
        for arm in order:
            if (iid, arm) in done:
                continue
            wt = worktree(row, arm)
            hybrids.apply(arm, wt)
            git(wt, "add", "-A")
            git(wt, "commit", "-q", "--no-verify", "--allow-empty", "-m", f"arm {arm}")
            base = git(wt, "rev-parse", "HEAD").stdout.strip()
            gd = Path(git(wt, "rev-parse", "--absolute-git-dir").stdout.strip())
            (gd / "ghm-base").write_text(base)
            t = tester(wt, row)
            ask = (f"<issue>\n{row['problem_statement']}\n</issue>\n\n"
                   "Resolve this issue in the repository: change non-test source files so the issue is fixed. "
                   f"The project's environment is not installed here. To run any command in its prepared environment "
                   f"with your current changes applied, use: {t} '<command>' (for example: {t} 'python -m pytest -x -q <test file>').")
            got = benchGHM.exam_ask(wt, ask, MODEL, "project,local", build=True, implements=True)
            if (got.get("usage") or {}).get("error"):        # it never began: a row would read as a failed try, and keep it from ever running
                print(iid, arm, "did not start: no row", flush=True)
                continue
            p = patch_of(wt, base)
            rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "instance_id": iid, "band": band, "arm": arm, "model": MODEL,
                   "patch": p, "cost": got.get("cost"), "tokens": got.get("tokens"), "seconds": got.get("seconds"),
                   "usage": got.get("usage")}
            with ROWS.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(iid, arm, f"${got.get('cost', 0):.3f}", len(p), "bytes patch", flush=True)


def grade():
    rows = [json.loads(l) for l in ROWS.open()]
    for arm in [a for a in sorted({r["arm"] for r in rows}) if not sys.argv[2:] or a in sys.argv[2:]]:
        preds = HERE / f"preds-{arm}.jsonl"
        with preds.open("w") as f:
            for r in rows:
                if r["arm"] == arm:
                    f.write(json.dumps({"instance_id": r["instance_id"], "model_name_or_path": arm, "model_patch": r["patch"]}) + "\n")
        subprocess.run([sys.executable, "-m", "swebench.harness.run_evaluation", "--dataset_name", "SWE-bench/SWE-bench_Verified",
                        "--predictions_path", str(preds), "--run_id", "ghm-" + arm.replace(":", "."), "--max_workers", "2"],
                       cwd=HERE, check=False)


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"select": select, "grade": grade}.get(cmd, lambda: run(sys.argv[2:]))()
