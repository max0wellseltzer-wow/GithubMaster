"""goal_50: test transcripts in Temp project folders (names containing 'Temp') and their dollars, so ledgers can note the exclusion.
Counts every .jsonl under those folders (main and subagents), dedupes on requestId, list prices, window 2026-10-18..2026-11-01 (14 days) and all time.
usage: python goal_50.py"""
import json, pathlib, collections, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lean_common import pr
root = pathlib.Path.home() / ".claude/projects"
seen = set()
tot = collections.defaultdict(float); tot_all = 0.0
nfile = nfile_win = nreq = nreq_win = 0
dirs_all = dirs_with = 0
kinds = collections.defaultdict(lambda: [0, 0, 0.0])   # kind -> files, folders, usd(14d)
first = last = None
for d in sorted(root.iterdir()):
    if not (d.is_dir() and "Temp" in d.name): continue
    dirs_all += 1
    fs = list(d.rglob("*.jsonl"))
    if fs: dirs_with += 1
    kind = "bench-queue/run" if "bench" in d.name else ("cap-test" if "cap-test" in d.name else ("tmp run-A/B" if "-run-" in d.name else "other test/scratch"))
    for f in fs:
        nfile += 1; kinds[kind][0] += 1
        win = False
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"type":"assistant"' not in line or len(line) > 3_000_000: continue
            try: e = json.loads(line)
            except ValueError: continue
            rid = e.get("requestId") or (e.get("message") or {}).get("id")
            if rid in seen: continue
            seen.add(rid); m = e.get("message") or {}; raw = m.get("usage") or {}
            w1 = (raw.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
            w5 = max((raw.get("cache_creation_input_tokens", 0) or 0) - w1, 0)
            p = pr(m.get("model"))
            c = ((raw.get("input_tokens", 0) or 0) * p[0] + w5 * p[1] + w1 * p[2] + (raw.get("cache_read_input_tokens", 0) or 0) * p[3] + (raw.get("output_tokens", 0) or 0) * p[4]) / 1e6
            ts = e.get("timestamp", "0")
            tot_all += c; nreq += 1
            first = min(first, ts) if first else ts; last = max(last, ts) if last else ts
            if ts >= "2026-10-18":
                tot["win"] += c; nreq_win += 1; kinds[kind][2] += c; win = True
        nfile_win += win
out = ["goal 50 transcripts in Temp project folders (excluded from the main study; test/bench/cap-test runs)",
       f"Temp folders: {dirs_all}; with at least one transcript: {dirs_with}; transcript files {nfile} (with a request in the last 14 days: {nfile_win})",
       f"requests (deduped on requestId): {nreq} all time, {nreq_win} in window; first {first}, last {last}",
       f"list-price dollars: ${tot_all:,.2f} all time, ${tot['win']:,.2f} in the last 14 days (2026-10-18..11-01)",
       "by kind (folder-name rule: 'bench' in name = bench; 'cap-test'; '-run-' = tmp run-A/B; else other): files and usd in window; folders named 'bench' hold no .jsonl (only tool-results), so they cost nothing here"]
for k, v in kinds.items(): out.append(f"  {k:20} files {v[0]:3}  usd(14d) ${v[2]:.2f}")
out.append("Note: these dollars are NOT in the 160-session total of goal_70 (which skips Temp folders) except where goal_70 adds them as one separate line. Ledgers can state: 'cost_truth excludes N Temp-folder test transcripts worth $X'.")
(pathlib.Path("C:/Autotrade/brain/library/lean-study/evidence/goal_50.txt")).write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
