"""One entry point for every check of GHM Jr, cheapest first, one report.

    python -B apps/free-plugin/bench_all.py            # tier 0: free checks only (no model calls)
    python -B apps/free-plugin/bench_all.py --tier 1   # + cheap benches (count, short-chat cost): about $10
    python -B apps/free-plugin/bench_all.py --tier 2   # + evals, design, study, free play with scan: about $60+

Each tier runs only if the one below passed. Before any model call, one tiny turn checks the model answers:
a usage limit once made five bench runs look like "no packet at all" (FINDINGS round 6), so a limit now stops
the run as VOID instead of scoring the plugin. The report goes to stdout and scratch/bench-all-<time>.md.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PY = [sys.executable, "-B"]

TIERS = {
    0: [("pack selftest", [*PY, "pack.py", "--selftest"], "PACK OK"),
        ("free play selftest", [*PY, "bench_freestyle.py", "--selftest"], "SELFTEST OK")],
    1: [("count: packet at reply 8, 13 facts", [*PY, "bench_count.py", "--runs", "6"], "COUNT OK"),
        ("short-chat cost, skill loads only on ghm", [*PY, "bench_cost.py", "--runs", "3", "--chats", "short"], "COST OK")],
    2: [("evals (all cases)", ["claude", "plugin", "eval", ".", "--runs", "3", "-j", "6", "--no-publish",
                               "--trust-plugin"], ""),
        ("design", [*PY, "bench_design.py", "--runs", "3"], ""),
        ("four-user study", [*PY, "bench_study.py", "--runs", "3"], "|"),
        ("free play", [*PY, "bench_freestyle.py"], "")],
}


def model_answers() -> str:
    """'' if one tiny headless turn reaches the model, else why not (usage limit, login, hook)."""
    sys.path.insert(0, str(HERE))
    from bench_design import claude_json
    try:
        data = claude_json("Reply with the word ok.", None, "sonnet", str(HERE), plugin=False)
    except Exception as e:  # noqa: BLE001 - any failure means the benches would measure nothing
        return str(e)[:200]
    text = data.get("result", "")
    return "" if "limit" not in text.lower() else text[:200]


def run_step(name: str, cmd: list[str], want: str) -> tuple[bool, str]:
    t = time.time()
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE, timeout=4 * 3600)
    text = (out.stdout + out.stderr).strip()
    ok = out.returncode == 0 and (want in text if want else True) and "VOID" not in text
    tail = "\n".join(text.splitlines()[-12:])
    return ok, f"### {name}: {'ok' if ok else 'FAIL'} ({time.time() - t:.0f}s)\n```\n{tail}\n```\n"


def main() -> int:
    if {"-h", "--help"} & set(sys.argv[1:]):    # asked how, not to run: a start writes a report under scratch/
        print(__doc__)
        return 0
    top = int(sys.argv[sys.argv.index("--tier") + 1]) if "--tier" in sys.argv else 0
    report, verdict = [f"# GHM Jr bench, tiers 0-{top}, {time.strftime('%Y-%m-%d %H:%M')}\n"], "BENCH OK"
    for tier in range(top + 1):
        if tier >= 1 and (why := model_answers()):
            report.append(f"### tier {tier}: VOID, the model did not answer: {why}\n")
            verdict = "BENCH VOID"
            break
        results = [run_step(*step) for step in TIERS[tier]]
        report += [r for _, r in results]
        if not all(ok for ok, _ in results):
            verdict = f"BENCH FAIL (tier {tier})"
            break
    text = "\n".join(report) + f"\n{verdict}\n"
    out = ROOT / "scratch" / f"bench-all-{time.strftime('%Y%m%d-%H%M')}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text + f"report: {out}")
    return 0 if verdict == "BENCH OK" else 1


if __name__ == "__main__":
    sys.exit(main())
