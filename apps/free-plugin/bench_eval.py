"""Run eval cases the way `claude plugin eval` cannot on its own: several named cases at once, a judge that reads
the criteria right, and results kept out of the plugin folder.

    python -B apps/free-plugin/bench_eval.py 21 05 17 19 10 [--runs 3] [--judge sonnet]
    python -B apps/free-plugin/bench_eval.py all

Why not call `claude plugin eval` directly:
- `--case` is one glob; given several times, only the last counts, and brace globs match nothing.
- Its default judge (haiku) failed replies that a Sonnet judge passes (17 and 19, 2026-12-23): it read
  "no new keys" as format keys and failed CANON.md's own branch ids.
- It writes `evals/results/` inside the plugin, which the pack must then skip.

Each case runs as its own `claude plugin eval` child, all in parallel. Results go to scratch/eval-results/<stamp>/.
Costs real usage. Not shipped in the zip. Prints one line per case and EVAL OK (no case below its no-plugin
baseline) or EVAL FAIL.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "scratch" / "eval-results" / time.strftime("%Y%m%d-%H%M%S")
FLAGS = {"--runs", "--judge"}


def arg(name: str, default: str) -> str:
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def cases(picks: list[str]) -> list[str]:
    names = sorted(p.name for p in (HERE / "evals").iterdir() if (p / "prompt.md").exists())
    if picks == ["all"]:
        return names
    found = []
    for p in picks:
        hit = [n for n in names if n == p or n.startswith(p + "-")]
        if len(hit) != 1:
            raise SystemExit(f"EVAL VOID: '{p}' matches {hit or 'no case'}; cases: {', '.join(names)}")
        found += hit
    return found


def score(name: str) -> bool:
    """Print one line for a finished case; True when it is not below the no-plugin baseline."""
    text = (OUT / f"{name}.log").read_text()
    if "hit your" in text and "limit" in text:  # a usage limit answered, not the model
        raise SystemExit(f"EVAL VOID: usage limit during {name}")
    res = OUT / f"{name}.json"
    if not res.exists():
        raise SystemExit(f"EVAL VOID: {name} wrote no result: {text[-300:]!r}")
    case = json.loads(res.read_text())["cases"][0]
    agg, runs = case["aggregates"], case["arms"]["with"]
    fails: dict[str, int] = {}
    for run in runs:
        for g in run["graders"]:
            if g.get("scored", True) and not g["passed"]:
                fails[g["name"]] = fails.get(g["name"], 0) + 1
    delta = agg.get("delta", 0)
    note = ", ".join(f"{k} failed {v}/{len(runs)}" for k, v in fails.items())
    print(f"{'ok ' if delta >= 0 else 'BAD'} {name}: with {agg['score']:.2f} without {agg.get('scoreWithout', 0):.2f}"
          f" delta {delta:+.2f}" + (f"  ({note})" if note else ""))
    return delta >= 0


def main() -> None:
    if {"-h", "--help"} & set(sys.argv):    # asked how, not to spend: every other start is paid model runs
        print(__doc__)
        return
    picks = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in FLAGS]
    todo = cases(picks or ["all"])
    OUT.mkdir(parents=True, exist_ok=True)
    procs: list = []
    for name in todo:
        while sum(p.poll() is None for _, p, _ in procs) >= 4:  # 4 cases x 6 runs at once: within the rate limit
            time.sleep(5)
        cmd = ["claude", "plugin", "eval", str(HERE), "--case", name, "--runs", arg("--runs", "3"), "-j", "6",
               "--judge-model", arg("--judge", "sonnet"), "--no-publish", "--trust-plugin",
               "--json", str(OUT / f"{name}.json"), "--report", str(OUT / f"{name}.html")]
        log = open(OUT / f"{name}.log", "w")
        procs.append((name, subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=HERE), log))
    bad = 0
    for name, proc, log in procs:
        proc.wait()
        log.close()
        bad += not score(name)
    print(f"results: {OUT}")
    print("EVAL OK" if not bad else f"EVAL FAIL ({bad} case(s) below the no-plugin baseline)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
