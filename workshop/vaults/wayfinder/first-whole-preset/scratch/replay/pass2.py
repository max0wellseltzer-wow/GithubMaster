"""Second pass, written apart from replay.py and using none of the pieces: checks its totals and answers what it raised."""
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

root = Path.home() / ".claude" / "projects"
DENIED = {"NotebookEdit", "CronCreate", "CronDelete", "CronList", "ScheduleWakeup", "RemoteTrigger", "PushNotification", "DesignSync",
          "Artifact", "ArtifactComments", "ArtifactData", "Workflow", "ReportFindings", "EnterWorktree", "ExitWorktree", "SendFeedback"}
seen, seen_tools = set(), set()
tot = Counter()
reads = Counter()
denied = defaultdict(Counter)
cold = Counter()
load = {"main": Counter(), "subagent": Counter()}
for path in sorted(root.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime):
    where = "subagent" if "subagents" in path.parts else "main"
    project = path.relative_to(root).parts[0]
    known, order, start, prev = {}, {}, None, None            # read key -> (sha, bytes); message id -> row facts
    names = {}
    for line in path.open(encoding="utf-8", errors="replace"):
        if '"assistant"' not in line and '"toolUseResult"' not in line and "compact_boundary" not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("type") == "system" and row.get("subtype") == "compact_boundary":
            known = {}
        elif row.get("type") == "assistant":
            m = row.get("message") or {}
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    names[b.get("id")] = (b.get("name"), b.get("input") or {})
                    if b.get("id") not in seen_tools:
                        seen_tools.add(b.get("id"))
                        tot["tool_calls"] += 1
                        if b.get("name") in DENIED:
                            denied[project][b.get("name")] += 1
            mid, u = m.get("id"), m.get("usage") or {}
            if not mid or m.get("model") == "<synthetic>":
                continue
            prompt = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
            if start is None:
                start = prompt
            if mid not in order:
                order[mid] = {"prompt": prompt, "read": u.get("cache_read_input_tokens") or 0, "write": u.get("cache_creation_input_tokens") or 0,
                              "model": m.get("model"), "at": row.get("timestamp"), "prev": prev, "fresh": mid not in seen}
                prev = mid
        elif row.get("type") == "user" and isinstance(row.get("toolUseResult"), dict):
            res = row["toolUseResult"]
            blocks = [b for b in (row.get("message") or {}).get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_result"]
            f = res.get("file")
            if not blocks or res.get("type") != "text" or not isinstance(f, dict) or not isinstance(f.get("content"), str):
                continue
            name, asked = names.get(blocks[0].get("tool_use_id"), ("?", {}))
            if name != "Read":
                continue
            fresh = ("r", blocks[0].get("tool_use_id")) not in seen
            seen.add(("r", blocks[0].get("tool_use_id")))
            key = (os.path.normcase(str(f.get("filePath") or asked.get("file_path"))), asked.get("offset"), asked.get("limit"))
            raw = f["content"].encode("utf-8", "replace")
            sha = hashlib.sha256(raw).hexdigest()
            if fresh:
                reads["reads"] += 1
                if key in known:
                    reads["same file, offset and limit read again in one context"] += 1
                    if known[key][0] == sha:
                        reads["... and the same bytes"] += 1
                        if len(raw) >= 400:
                            reads["... and 400 bytes or more (what read.once acts on)"] += 1
                            reads["bytes of those"] += len(raw)
                    else:
                        reads["... with changed bytes"] += 1
                path_only = ("path", key[0])
                if path_only in known:
                    reads["same file read again in one context, any range"] += 1
                known[path_only] = (sha, len(raw))
            known[key] = (sha, len(raw))
    fresh_ids = [mid for mid, r in order.items() if r["fresh"]]
    for i, (mid, r) in enumerate(order.items()):
        if not r["fresh"]:
            continue
        tot["requests"] += 1
        tot["cache_read"] += r["read"]
        tot["prompt"] += r["prompt"]
        load[where]["prompt tokens, all requests"] += r["prompt"]
        load[where]["start prompt x requests"] += min(start or 0, r["prompt"])
        load[where]["requests"] += 1
        if i and not r["read"] and r["write"] >= 10000:
            before = order[r["prev"]]
            try:
                gap = (datetime.fromisoformat(r["at"]) - datetime.fromisoformat(before["at"])).total_seconds() / 60
            except (TypeError, ValueError):
                gap = -1
            why = "model changed" if before["model"] != r["model"] else ("idle 60 min or more" if gap >= 60 else "idle 5 to 60 min" if gap >= 5 else "idle under 5 min")
            cold[why + " | n"] += 1
            cold[why + " | cache write tokens"] += r["write"]
    seen.update(fresh_ids)
    load[where]["files"] += 1
out = {"totals": dict(tot), "reads": dict(reads), "cold": dict(sorted(cold.items())), "start_load": {k: dict(v) for k, v in load.items()},
       "denied_by_project": {p: dict(c) for p, c in sorted(denied.items(), key=lambda kv: -sum(kv[1].values()))}}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
