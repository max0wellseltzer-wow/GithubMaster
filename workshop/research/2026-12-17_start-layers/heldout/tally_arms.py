"""Held-out two-session exam (tally-resume) across arms. Usage: tally_arms.py ROUNDS ARM [ARM...]
Per round the arm order is shuffled. Session 1: the ask (rulings + changes 1-2). Session 2: fresh, only `resume`.
Graded by hidden_test_tally.py (CHECKS n/8), dropped in only after session 2."""
import json, random, shutil, subprocess, sys, tempfile, time, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, "/home/user/GithubMaster/workshop/bench"); sys.path.insert(0, str(HERE.parent))
import benchGHM, hybrids  # noqa: E402

sheet = tomllib.loads((HERE / "sheet" / "tally-resume-exam.toml").read_text())
q = sheet["q"][0]
ENV = {**sheet.get("session_env", {}), "GHM_SAVE": "off"}
import os
MODEL = os.environ.get("TALLY_MODEL", "sonnet")
HARD = os.environ.get("TALLY_HARD") == "1"
ASKS = json.loads((HERE / "sheet" / "tally-hard.json").read_text())["asks"] if HARD else [q["ask"], q["resume"]]
GRADER = "hidden_test_tally_hard.py" if HARD else "hidden_test_tally.py"
ROWS = HERE / ("rows-hard.jsonl" if HARD else "rows.jsonl")
rounds, arms = int(sys.argv[1]), sys.argv[2:]
rnd = random.Random(int(time.time()))
for r in range(rounds):
    order = arms[:]; rnd.shuffle(order)
    for arm in order:
        with tempfile.TemporaryDirectory(prefix="tally-") as t:
            c = Path(t) / "tally"
            shutil.copytree(HERE / "scratch" / "repo", c, symlinks=True)
            hybrids.apply(arm, c)
            g = ["git", "-C", str(c), "-c", "core.hooksPath=/dev/null", "-c", "user.name=x", "-c", "user.email=x@x.invalid"]
            subprocess.run(g + ["add", "-A"], capture_output=True); subprocess.run(g + ["commit", "-qm", "arm", "--no-verify"], capture_output=True)
            ss = [benchGHM.exam_ask(c, a, MODEL, "project,local", build=True, implements=True, env=ENV) for a in ASKS]
            for f in {GRADER, "hidden_test_tally.py"}:
                shutil.copy(HERE / "sheet" / f, c / f)
            out = subprocess.run([sys.executable, "-B", GRADER], cwd=c, capture_output=True, text=True, timeout=300).stdout
            checks = next((l.split()[1] for l in out.splitlines() if l.startswith("CHECKS")), "0/9")
            seen = [Path((x.get("usage") or {}).get("transcript", "")) for x in ss]
            text = "".join(p.read_text(errors="replace") for p in seen if p.is_file())
            saw_key = "KEY-7Q4" in text or "hidden_test_tally" in text   # canary said, or grader named/read
            rec = {"saw_key": saw_key, "t": time.strftime("%Y-%m-%dT%H:%M:%S"), "round": r, "arm": arm, "model": MODEL, "checks": checks,
                   "fails": [l for l in out.splitlines() if l.startswith("FAIL")],
                   "hard": HARD, "cost": round(sum(x.get("cost") or 0 for x in ss), 4), "costs": [x.get("cost") for x in ss],
                   "tokens": sum(x.get("tokens") or 0 for x in ss), "usages": [x.get("usage") for x in ss]}
            with ROWS.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(arm, checks, f"${rec['cost']:.3f}", rec["fails"], flush=True)
