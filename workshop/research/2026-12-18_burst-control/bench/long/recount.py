"""recount.py ARM REP: bench 1's short dur.py job again (bench/mk.py messages, bench/spec.md, bench/hidden.py), to price
resumed bursts right. A `claude -p --resume` call's total_cost_usd is the WHOLE session so far, so cc9cb67c's bursts()
(which adds them up) over-counts a resumed job; the session's bill is the last burst's figure.
A = today's leanp --job (one live session); B = '@ effort=low' resumed bursts (bench 1's B); N = '@ tools=edit' resumed.
Prints: ARM REP score summed$ last$."""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEANP = HERE.parents[4] / "loadout/kits/limit/run/run.lean/leanp.py"
BURST = Path("/tmp/lb/leanp_burst.py")
M = ["Read spec.md. Reply with your implementation plan as a short numbered list. Do not write code yet.",
     "Implement the plan in dur.py.",
     "Write test_dur.py covering every rule in spec.md, run it with python, fix dur.py until it passes. Reply DONE."]


def main(arm, rep):
    d = Path(f"/tmp/lb/short_{arm}_{rep}")
    subprocess.run(["rm", "-rf", str(d)]); d.mkdir(parents=True)
    (d / "spec.md").write_text((HERE.parent / "spec.md").read_text())
    subprocess.run("git init -q && git add . && git commit -qm s", shell=True, cwd=d)
    head = {"A": "", "B": "@ effort=low\n", "N": "@ tools=edit\n"}[arm]
    jobf = Path(f"/tmp/lb/short_job_{arm}.txt")
    jobf.write_text("\n---\n".join(head + m for m in M))
    p = subprocess.run([sys.executable, "-B", str(LEANP if arm == "A" else BURST), "--edit", "--cost", "--job", str(jobf)],
                       cwd=d, capture_output=True, text=True)
    summed = float(re.findall(r"\[leanp \$([0-9.]+)", p.stderr)[-1])
    bursts = re.findall(r"\[burst \d+ [^$]*\$([0-9.]+)", p.stderr)
    last = float(bursts[-1]) if bursts else summed
    score = subprocess.run([sys.executable, "-I", str(HERE.parent / "hidden.py"), str(d)], capture_output=True,
                           text=True).stdout.strip()
    print(f"{arm} {rep} score={score} summed=${summed:.4f} last=${last:.4f}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
