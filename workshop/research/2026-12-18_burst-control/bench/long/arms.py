"""arms.py ARM REP: the 14-message todo.py job (steps.txt) in a fresh git repo under /tmp/lb, one arm, one run.
A  one live session: today's `leanp --job` (all messages to one stream-json session)
R  resumed bursts: each message one `claude -p` call that resumes the last one's session (leanp at cc9cb67c, '@ tools=edit')
F  fresh bursts: each message a new session with no history, tools on; state only in todo.py ('@ tools=edit fresh=yes')
O  fresh one-call bursts: each message one `leanp --oneshot` call, no tools, todo.py packed in, whole file back
Prints: ARM REP score=N/14 $usd seconds. The burst leanp is cc9cb67c's file: git show cc9cb67c:loadout/kits/limit/run/run.lean/leanp.py"""
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEANP = HERE.parents[4] / "loadout/kits/limit/run/run.lean/leanp.py"
BURST = Path("/tmp/lb/leanp_burst.py")
MSGS = [m.strip() for m in (HERE / "steps.txt").read_text().split("\n---\n")]


def main(arm, rep):
    d = Path(f"/tmp/lb/run_{arm}_{rep}")
    subprocess.run(["rm", "-rf", str(d)]); d.mkdir(parents=True)
    subprocess.run("git init -q && git commit -q --allow-empty -m s", shell=True, cwd=d)
    err, t0, usd = "", time.time(), 0.0
    if arm in "ARF":
        head = {"A": "", "R": "@ tools=edit\n", "F": "@ tools=edit fresh=yes\n"}[arm]
        jobf = Path(f"/tmp/lb/job_{arm}.txt")
        jobf.write_text("\n---\n".join(head + m for m in MSGS))
        p = subprocess.run([sys.executable, "-B", str(LEANP if arm == "A" else BURST), "--edit", "--cost", "--job",
                            str(jobf)], cwd=d, capture_output=True, text=True)
        err = p.stderr
        usd = float(re.findall(r"\[leanp \$([0-9.]+)", err)[-1])
    else:
        for m in MSGS:
            p = subprocess.run([sys.executable, "-B", str(LEANP), "--oneshot", m, "todo.py"], cwd=d,
                               capture_output=True, text=True)
            err += p.stderr
            usd += sum(float(x) for x in re.findall(r"\[leanp oneshot \$([0-9.]+)", p.stderr))
    (Path(f"/tmp/lb/run_{arm}_{rep}.err")).write_text(err)
    score = subprocess.run([sys.executable, "-I", str(HERE / "hidden.py"), str(d)], capture_output=True,
                           text=True).stdout.strip().splitlines()
    print(f"{arm} {rep} score={score[-1] if score else '?'} ${usd:.4f} {time.time() - t0:.0f}s "
          f"fails={'; '.join(score[:-1])[:200]}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
