"""Ticket 22-levers: sit e68's task t3 (haiku, bare, no skill needed) with one environment lever set per arm.

    python sit_levers.py <arm> [<arm> ...] [--runs N] [--model haiku]
    python sit_levers.py --table            # every lv- row in usage.txt: arm, runs, right, median $, range

Each arm is `bare` (no .claude folder) plus the env in LEVERS below; `lv-base` sets nothing. The bench's own exam()
does the copy, the grading and one usage.txt row per run; only the preset step is swapped (nothing to install) and
the env is set around the call, so the session inherits it. Every arm also inherits this cloud session's own env
(BASH_MAX_OUTPUT_LENGTH 12000, FILE_READ_MAX_OUTPUT_TOKENS 8000, ENABLE_TOOL_SEARCH, ...), alike.
Cost is the CLI's own total_cost_usd (the real cache tier it wrote: 5m or 1h); --table shows the 1h writes beside it.
"""
import hashlib
import json
import os
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "e68-skill-access"))
sys.path.insert(0, str(HERE.parents[3] / "bench"))
import benchGHM as bench  # noqa: E402
from sit_skill_arms import TASKS  # noqa: E402

LEVERS = {
    "lv-base": {},
    "lv-nocache": {"DISABLE_PROMPT_CACHING": "1"},              # the known answer: must COST (verify the verifier)
    "lv-compact5": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "5"},
    "lv-effort-low": {"CLAUDE_CODE_EFFORT_LEVEL": "low"},
    "lv-nothink": {"CLAUDE_CODE_DISABLE_THINKING": "1"},
    "lv-noadaptive": {"CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING": "1"},
    "lv-nointerleave": {"DISABLE_INTERLEAVED_THINKING": "1"},
    "lv-think1k": {"MAX_THINKING_TOKENS": "1024"},
    "lv-out2k": {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "2000"},
    "lv-bash2k": {"BASH_MAX_OUTPUT_LENGTH": "2000"},
    "lv-read2k": {"CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "2000"},
}


class Nothing:
    def apply(self, name, copy, without=()):
        pass


def table():
    rows = [json.loads(l) for l in bench.USAGE.read_text(encoding="utf-8").splitlines() if '"lv-' in l]
    base = [r["cost_list_usd"] for r in rows if r["arm"] == "lv-base"]
    b = statistics.median(base) if base else None
    print("arm\truns\tright\tmedian$\trange$\tvs base\tcache_w\tw_1h\tcache_r\tthink\tout\tturns\tcompactions")
    for arm in LEVERS:
        rs = [r for r in rows if r["arm"] == arm]
        if not rs:
            continue
        c = [r["cost_list_usd"] for r in rs]
        m = statistics.median(c)
        med = lambda k: int(statistics.median(int(r.get(k) or 0) for r in rs))
        print(arm, len(rs), sum(r["verdict"] == "RIGHT" for r in rs), f"{m:.4f}", f"{min(c):.4f}-{max(c):.4f}",
              f"{(m / b - 1) * 100:+.0f}%" if b else "-", med("cache_write"), med("cache_write_1h"), med("cache_read"),
              med("thinking"), med("out"), med("turns"), med("compactions"), sep="\t")


def main(argv):
    if argv[:1] == ["--table"]:
        return table() or 0
    runs = int(argv[argv.index("--runs") + 1]) if "--runs" in argv else 1
    model = argv[argv.index("--model") + 1] if "--model" in argv else "haiku"
    arms = [w for i, w in enumerate(argv) if not w.startswith("--") and (i == 0 or argv[i - 1] not in ("--runs", "--model"))]
    bench.preset_tool = Nothing
    bench.pieces_sha = lambda name: hashlib.sha256(json.dumps(LEVERS[name], sort_keys=True).encode()).hexdigest()[:12]
    task = TASKS["t3"]
    sheet = {"q": [{"id": "e68-t3", **task}], "_dir": str(HERE.parent / "e68-skill-access")}
    label = f"lv-t3 {hashlib.sha256(json.dumps(task, sort_keys=True).encode()).hexdigest()[:12]}"
    for _ in range(runs):
        for arm in arms:
            keep = dict(os.environ)
            os.environ.update(LEVERS[arm])
            try:
                bench.exam(bench.G.parent, sheet, model, bench.EXAMS, label=label, arm=arm)
            finally:
                os.environ.clear()
                os.environ.update(keep)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
