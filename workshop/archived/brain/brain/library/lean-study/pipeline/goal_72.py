"""goal_72: unused weekly allowance. Reads ~/.claude/mods-data/limit_log.jsonl (statusline readings of the 7-day plan %), runs tools/limit_fit.py
(walls from transcripts: weeks where the 7-day limit rejected a request), and states what history exists. Resets are Thursdays 14:00 UTC
(the walls in limit_fit.py all reset at 14:00 UTC).
usage: python goal_72.py"""
import json, os, subprocess, datetime as D, collections, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
LOG = os.path.expanduser("~/.claude/mods-data/limit_log.jsonl")
rows = []
for l in open(LOG, encoding="utf-8"):
    l = l.strip()
    if not l: continue
    try: rows.append(json.loads(l))
    except ValueError: pass
U = D.timezone.utc
f = lambda t: D.datetime.fromtimestamp(t, U).strftime("%Y-%m-%d %H:%M")
seven = [(r["t"], r["seven_day"]) for r in rows if r.get("seven_day") is not None]
out = ["goal 72 unused weekly allowance"]
out.append(f"limit_log.jsonl: {len(rows)} readings ({len(seven)} with a 7-day value), first {f(rows[0]['t'])} UTC, last {f(rows[-1]['t'])} UTC, sessions {len(set(r['session'] for r in rows))}")
day = collections.defaultdict(list)
for t, v in seven: day[f(t)[:10]].append(v)
for d in sorted(day): out.append(f"  {d}: {len(day[d])} readings, 7-day % from {day[d][0]} to {day[d][-1]} (min {min(day[d])}, max {max(day[d])})")
# the week that is running: reset 2026-11-05 14:00 UTC; started 2026-10-29 13:00 UTC (EDT)
start = D.datetime(2026, 10, 29, 14, 0, tzinfo=U).timestamp(); reset = D.datetime(2026, 11, 5, 14, 0, tzinfo=U).timestamp()
cur = [(t, v) for t, v in seven if t >= start]
if cur:
    t0, v0 = cur[0]; t1, v1 = cur[-1]
    out.append(f"\nweek 2026-10-29..11-05: first reading in log {f(t0)} at {v0}% (the log starts after the week began, so % before that is unlogged); last {f(t1)} at {v1}%")
    el = (t1 - start) / 86400; left = (reset - t1) / 86400
    out.append(f"  elapsed {el:.1f} days of 7.04; {left:.1f} days left to the reset. Average pace since the week began: {v1/el:.1f} %/day (not measured within the window; assumes the new week began at 0% at 10-29 14:00 UTC; unlogged).")
    proj = v1 + (v1 / el) * left
    out.append(f"  PROJECTION (not a measurement): at that pace the week ends near {proj:.0f}%; unused near {max(0, 100 - proj):.0f}%. Last three weeks hit the wall, so the pace is not steady.")
    out.append(f"  Last 24 h of log: {[v for t, v in seven if t > t1 - 86400][0]}% -> {v1}%.")
out.append("")
out.append("Past weeks: the log only has this week. For earlier weeks the only evidence is the transcript walls below (the week reached 100%, so unused = 0 for those weeks).")
out.append("Weeks before 10-08 have no meter history in this PC's data (transcripts older than the wall-search window, no statusline log). Missing: a daily 7-day % reading for any week before 10-29, and any claude.ai / cloud use (not in transcripts).")
out.append("")
out.append("--- tools/limit_fit.py output (run now) ---")
p = subprocess.run([sys.executable, "C:/Autotrade/tools/limit_fit.py"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd="C:/Autotrade")
out.append(p.stdout.strip() or p.stderr.strip())
out.append("")
out.append("evidence/usage_2026-10-31_1256.txt: one /usage snapshot (week 38% used at that time, resets Nov 5 9am); it holds no per-week history.")
out.append("tools/usage_meter.py: counts tokens per day from transcripts, not plan %, so it cannot give unused allowance by itself.")
out.append("Conclusion: unused allowance is NOT measurable for past weeks from these data. Weeks to 10-15, 10-22 and 10-29 hit 100% (unused 0); the week to 10-08 also hit a wall. The running week has a partial log only.")
open("C:/Autotrade/brain/library/lean-study/evidence/goal_72.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out[:22]))
