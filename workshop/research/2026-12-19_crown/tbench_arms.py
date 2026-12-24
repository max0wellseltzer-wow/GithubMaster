"""Terminal-Bench 2.0 (Harbor, the official harness), GHM presets as arms.

    python -B tbench_arms.py select [--easy 4 --medium 8 --hard 4]   pre-register the task panel (seeded) in tbench_plan.json
    python -B tbench_arms.py run ARM [ARM ...] [--model M] [--attempts K] [--concurrent N]
    python -B tbench_arms.py rows       every Harbor trial under jobs/ as one row in tbench_rows.jsonl
    python -B tbench_arms.py report     per arm: pass share, $ and tokens a task, paired against bare
    python -B tbench_arms.py --selftest

Arms are GHM preset names (bare = Harbor's Claude Code agent unchanged). Same model, same tasks, same harness: the
preset is the one change (tbench/ghm_agent.py). The panel is written once, before any run, and every arm runs
all of it, so rows pair by task. Harbor records reward (the task's own tests) and cost_usd and tokens per trial.

Needs, on the machine that runs it: Docker that can pull from Docker Hub (the tasks' images; anonymous pulls hit
429 in a shared cloud container), and Anthropic API access from inside the task containers (ANTHROPIC_API_KEY in
the environment; Harbor passes it in). Neither is true in a GHM cloud container on 2026-12-19: see FINDINGS.md.
"""
from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE / "tbench_plan.json"
ROWS = HERE / "tbench_rows.jsonl"
JOBS = Path(os.environ.get("TB_JOBS", "/tmp/ghm-tbench-jobs"))
TASKS = Path(os.environ.get("TB_TASKS", "/tmp/tb2"))       # `harbor download terminal-bench@2.0 -o /tmp/tb2`
DATASET = "terminal-bench@2.0"
MODEL = os.environ.get("TB_MODEL", "anthropic/claude-haiku-5-5")
SEED = 20261219


def task_meta() -> dict[str, str]:
    """{task name: difficulty} from the downloaded dataset."""
    out = {}
    for toml in sorted(TASKS.rglob("task.toml")):
        meta = tomllib.loads(toml.read_text(encoding="utf-8")).get("metadata", {})
        out[toml.parent.name] = meta.get("difficulty", "unknown")
    return out


def select(easy: int = 4, medium: int = 8, hard: int = 4) -> list[str]:
    meta = task_meta()
    if not meta:
        sys.exit(f"no tasks under {TASKS}: run `harbor download {DATASET} -o {TASKS}` first")
    rnd = random.Random(SEED)
    pick = []
    for band, n in (("easy", easy), ("medium", medium), ("hard", hard)):
        pool = sorted(t for t, d in meta.items() if d == band)
        rnd.shuffle(pool)
        pick += pool[:n]
    PLAN.write_text(json.dumps({"seed": SEED, "dataset": DATASET, "model": MODEL, "tasks": pick,
                                "written": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1) + "\n", encoding="utf-8")
    return pick


def command(arm: str, tasks: list[str], model: str, attempts: int, concurrent: int) -> list[str]:
    cmd = ["harbor", "run", "-d", DATASET, "-e", "docker", "-m", model, "--agent", "ghm_agent:GHMClaudeCode",
           "--ak", f"preset={arm}", "-n", str(concurrent), "-k", str(attempts), "-o", str(JOBS / arm)]
    for t in tasks:
        cmd += ["-i", t]
    return cmd


def run(arms: list[str], model: str, attempts: int, concurrent: int) -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(HERE / "tbench"), os.environ.get("PYTHONPATH", "")]))
    worst = 0
    for arm in arms:
        print(f"== {arm}: {len(plan['tasks'])} tasks x {attempts}", flush=True)
        worst = max(worst, subprocess.run(command(arm, plan["tasks"], model, attempts, concurrent), env=env).returncode)
    return worst


def reward_of(result: dict) -> float | None:
    v = result.get("verifier_result") or {}
    rewards = v.get("rewards") or {}
    if "reward" in rewards:
        return float(rewards["reward"])
    return float(v["reward"]) if isinstance(v.get("reward"), (int, float)) else None


def row_of(result: dict) -> dict | None:
    """One trial as a row, or None for a trial that never reached the agent (an infrastructure fault is not a
    failed task: counting it would grade Docker Hub, not the preset)."""
    agent = result.get("agent_result") or {}
    reward = reward_of(result)
    if reward is None:
        return None
    cfg = result.get("config", {}).get("agent", {})
    return {"bench": result.get("source") or "terminal-bench", "task": result.get("task_name"),
            "arm": (cfg.get("kwargs") or {}).get("preset", "bare"), "model": cfg.get("model_name"),
            "right": reward >= 1.0, "reward": reward, "cost_usd": agent.get("cost_usd"),
            "tokens_in": agent.get("n_input_tokens"), "tokens_cache": agent.get("n_cache_tokens"),
            "tokens_out": agent.get("n_output_tokens"), "t": result.get("finished_at"), "trial": result.get("id")}


def rows() -> list[dict]:
    seen, out = set(), []
    for path in sorted(JOBS.rglob("result.json")):
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if "task_name" not in result:            # the job's own summary, not a trial
            continue
        row = row_of(result)
        if row and row["trial"] not in seen:
            seen.add(row["trial"])
            out.append(row)
    ROWS.write_text("".join(json.dumps(r) + "\n" for r in out), encoding="utf-8")
    return out


def report(data: list[dict]) -> list[str]:
    """Pass share and median $ a task per arm; against bare, on the tasks both ran (paired)."""
    by: dict[str, dict[str, list[dict]]] = {}
    for r in data:
        by.setdefault(r["arm"], {}).setdefault(r["task"], []).append(r)
    lines = [f"{'arm':14} {'tasks':>5} {'pass':>6} {'$ a task':>9} {'v bare: pass pts':>17} {'cost x':>7}"]
    base = by.get("bare", {})
    for arm, tasks in sorted(by.items()):
        share = statistics.fmean(r["right"] for t in tasks.values() for r in t)
        costs = [r["cost_usd"] for t in tasks.values() for r in t if r["cost_usd"]]
        both = sorted(set(tasks) & set(base))
        pts = cx = "-"
        if arm != "bare" and both:
            pts = f"{100 * (statistics.fmean(r['right'] for t in both for r in tasks[t]) - statistics.fmean(r['right'] for t in both for r in base[t])):+.1f}"
            ratios = [statistics.fmean(r["cost_usd"] for r in tasks[t]) / statistics.fmean(r["cost_usd"] for r in base[t])
                      for t in both if all(r["cost_usd"] for r in tasks[t] + base[t])]
            cx = f"{statistics.geometric_mean(ratios):.2f}" if ratios else "-"
        lines.append(f"{arm:14} {len(tasks):5} {share:6.0%} {(statistics.median(costs) if costs else 0):9.3f} {pts:>17} {cx:>7}")
    return lines


def selftest() -> bool:
    ok = row_of({"task_name": "x", "source": "terminal-bench", "id": "1",
                 "config": {"agent": {"kwargs": {"preset": "crown"}, "model_name": "m"}},
                 "agent_result": {"cost_usd": 0.5, "n_input_tokens": 10}, "verifier_result": {"rewards": {"reward": 1.0}}})
    no_agent = row_of({"task_name": "x", "id": "2", "config": {}, "agent_result": None, "verifier_result": None})
    lines = report([{"arm": "bare", "task": "a", "right": False, "cost_usd": 1.0},
                    {"arm": "crown", "task": "a", "right": True, "cost_usd": 0.5}])
    cmd = command("crown", ["a", "b"], "m", 2, 3)
    checks = [ok and ok["arm"] == "crown" and ok["right"] and ok["cost_usd"] == 0.5, no_agent is None,
              "+100.0" in lines[-1] and "0.50" in lines[-1], cmd.count("-i") == 2 and "preset=crown" in cmd]
    print("tbench_arms selftest:", "ok" if all(checks) else f"FAIL {checks}")
    return all(checks)


def main(argv: list[str]) -> int:
    def opt(name: str, default):
        return type(default)(argv[argv.index(name) + 1]) if name in argv else default
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if selftest() else 1
    if argv[0] == "select":
        print("\n".join(select(opt("--easy", 4), opt("--medium", 8), opt("--hard", 4))))
        return 0
    if argv[0] == "run":
        arms = [a for a in argv[1:] if not a.startswith("--") and a not in
                {str(opt(f, "")) for f in ("--model", "--attempts", "--concurrent")}]
        return run(arms, opt("--model", MODEL), opt("--attempts", 1), opt("--concurrent", 2))
    if argv[0] == "rows":
        print(f"{len(rows())} rows -> {ROWS}")
        return 0
    if argv[0] == "report":
        data = [json.loads(x) for x in ROWS.read_text(encoding="utf-8").splitlines()] if ROWS.exists() else rows()
        print("\n".join(report(data)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
