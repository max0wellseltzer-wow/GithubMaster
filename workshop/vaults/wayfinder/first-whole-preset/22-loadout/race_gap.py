"""How close budget.fresh came to speaking in each race run: rent / buy at every turn boundary (22-race.md).
    python race_gap.py [--since N]     rows of usage.txt after line N; 1.00 or more = it would have spoken."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "workshop" / "bench"))
import benchGHM as b
tool = b.kit("budget/budget.fresh/fresh_start.py")
since = int(sys.argv[sys.argv.index("--since") + 1]) if "--since" in sys.argv else 0
rows = [json.loads(l) for l in (ROOT / "workshop/bench/usage.txt").read_text().splitlines()[since:] if '"q": "race-' in l]
runs = []
for r in rows:
    if not runs or r["q"] != runs[-1][0]["q"] or r.get("phase", 1) <= runs[-1][-1].get("phase", 1):
        runs.append([])
    runs[-1].append(r)
for run in runs:
    ratios, streams = [], []
    for r in run:
        streams.append(r["transcript"])
        seen, ctx = set(), []
        for p in streams:
            for line in Path(p).read_text(errors="replace").splitlines():
                try: e = json.loads(line)
                except ValueError: continue
                m = e.get("message") if isinstance(e, dict) else None
                if not isinstance(m, dict): continue
                u = m.get("usage")
                if e.get("type") != "assistant" or e.get("parent_tool_use_id") or not u or m.get("id") in seen: continue
                seen.add(m["id"]); ctx.append(u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0))
        start = max([i for i in range(1, len(ctx)) if ctx[i] < 0.7 * ctx[i - 1]], default=0)
        fresh = ctx[0] + 18000
        rent = sum(tool.CR * max(c - fresh, 0) for c in ctx[start:])
        ratios.append(round(rent / ((tool.CW1H - tool.CR) * fresh), 2))
    print(run[0]["q"], run[0]["verdict"], "rent/buy by turn:", ratios, "speaks:", tool.verdict(ctx, cw=tool.CW1H)[0])
