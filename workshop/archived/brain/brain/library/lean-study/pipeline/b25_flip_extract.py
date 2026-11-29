"""b25_flip_extract.py: the decision-flip test of compaction (row 25, 2026-10-31_what-forgetting-costs.md), part 1.
From main transcripts of the last 30 days, pick compaction points whose next action is a decision, and write for each:
  <id>_S.txt  only what the session had after compacting (its summary)
  <id>_F.txt  the last stretch of full context before compacting (control)
  <id>_R.txt  what the session really did next (never shown to the copies)
usage: python -B b25_flip_extract.py <outdir> [n=20]   Reads one line at a time; files stay in <outdir>, not committed."""
import json
import random
import sys
import time
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ROOT = Path.home() / ".claude/projects/C--Autotrade"
CUT = time.time() - 30 * 86400
F_CHARS = 70000
random.seed(20261101)


def plain(msg):
    c = (msg or {}).get("content")
    if isinstance(c, str):
        return c
    parts = []
    for b in c or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text":
            parts.append(b.get("text", ""))
        elif b.get("type") == "tool_use":
            parts.append(f"[tool {b.get('name')}: {json.dumps(b.get('input'))[:600]}]")
        elif b.get("type") == "tool_result":
            parts.append(f"[result: {str(b.get('content'))[:1500]}]")
    return "\n".join(parts)


points = []
for path in ROOT.glob("*.jsonl"):
    if path.stat().st_mtime < CUT:
        continue
    window = []  # rolling full context, as (role, text)
    size = 0
    pending = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            kind = r.get("type")
            if kind not in ("user", "assistant"):
                continue
            msg = r.get("message") or {}
            text = plain(msg)
            if r.get("isCompactSummary"):
                pending = {"file": path.stem, "summary": text, "before": list(window), "real": []}
                window, size = [], 0
                continue
            if pending is not None:
                if kind == "assistant":
                    pending["real"].append(text)
                    # enough of the reply to see the decision: first text or tool calls of the next 2 assistant rows
                    if len(pending["real"]) >= 2:
                        points.append(pending)
                        pending = None
                elif "tool_result" not in line[:4000]:
                    # Max typed right after the compaction: his words would decide the action, so this point is not a test
                    pending = None
            window.append((kind, text))
            size += len(text)
            while size > F_CHARS * 2 and len(window) > 1:
                size -= len(window.pop(0)[1])

# a decision, not a mechanical step: the real next action says something, and the summary is not trivially short
good = [p for p in points if len(p["summary"]) > 1500 and any(len(t) > 80 for t in p["real"])]
per_file = {}
random.shuffle(good)
picked = []
for p in good:
    if per_file.get(p["file"], 0) < 2:
        per_file[p["file"]] = per_file.get(p["file"], 0) + 1
        picked.append(p)
    if len(picked) == N:
        break
for i, p in enumerate(picked):
    pid = f"p{i:02d}"
    (out / f"{pid}_S.txt").write_text(p["summary"], encoding="utf-8")
    full, size = [], 0
    for role, text in reversed(p["before"]):
        full.append(f"--- {role} ---\n{text}")
        size += len(text)
        if size > F_CHARS:
            break
    (out / f"{pid}_F.txt").write_text("\n".join(reversed(full))[-F_CHARS:], encoding="utf-8")
    (out / f"{pid}_R.txt").write_text("\n".join(p["real"])[:3000], encoding="utf-8")
print(json.dumps({"points_found": len(points), "usable": len(good), "picked": len(picked), "sessions": len(per_file),
                  "mean_summary_chars": sum(len(p["summary"]) for p in picked) // max(len(picked), 1)}))
