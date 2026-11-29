"""Read only. What failed calls are, grouped by engine version, 14 days. First 45 characters of each error, digits masked."""
import collections
import json
import re
import time
from pathlib import Path

ROOT = Path.home() / ".claude/projects/C--Autotrade"
CUT = time.time() - 14 * 86400
EARLY = {"2.1.301", "2.1.302"}
LATE = {"2.1.314", "2.1.316"}
tally = {"early": collections.Counter(), "late": collections.Counter()}
reqs = {"early": 0, "late": 0}
for path in ROOT.rglob("*.jsonl"):
    if path.stat().st_mtime < CUT:
        continue
    seen = set()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"usage"' not in line and '"is_error":true' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            v = r.get("version")
            side = "early" if v in EARLY else "late" if v in LATE else None
            if not side:
                continue
            msg = r.get("message") or {}
            if msg.get("usage") and msg.get("id") not in seen:
                seen.add(msg.get("id"))
                reqs[side] += 1
            if isinstance(msg.get("content"), list):
                for c in msg["content"]:
                    if isinstance(c, dict) and c.get("is_error"):
                        t = c.get("content")
                        if isinstance(t, list):
                            t = " ".join(str(x.get("text", "")) for x in t if isinstance(x, dict))
                        tally[side][re.sub(r"\d+", "#", str(t))[:45]] += 1
for side in tally:
    print(side, "requests", reqs[side], "failed", sum(tally[side].values()))
all_keys = set(tally["early"]) | set(tally["late"])
rows = sorted(all_keys, key=lambda k: -(tally["late"][k] / max(reqs["late"], 1) - tally["early"][k] / max(reqs["early"], 1)))
print("largest rises, failed per 100 requests, early then late")
for k in rows[:8]:
    print(f"  {100 * tally['early'][k] / reqs['early']:5.2f} {100 * tally['late'][k] / reqs['late']:5.2f}  {k!r}")
print("largest falls")
for k in rows[-4:]:
    print(f"  {100 * tally['early'][k] / reqs['early']:5.2f} {100 * tally['late'][k] / reqs['late']:5.2f}  {k!r}")
