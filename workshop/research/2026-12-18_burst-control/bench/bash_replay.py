"""Replay every Bash call and its output from a transcript through skill_cue.from_bash; count cues."""
import json
import sys
from collections import Counter

sys.path.insert(0, sys.argv[1] + "/.claude/hooks")
import skill_cue  # noqa: E402

calls, cues = {}, Counter()
n = 0
for line in open(sys.argv[2], encoding="utf-8"):
    r = json.loads(line)
    content = (r.get("message") or {}).get("content")
    if not isinstance(content, list):
        continue
    for b in content:
        if b.get("type") == "tool_use" and b.get("name") == "Bash":
            calls[b["id"]] = b["input"].get("command", "")
        elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
            out = b.get("content")
            out = "\n".join(x.get("text", "") for x in out) if isinstance(out, list) else str(out)
            n += 1
            for k in skill_cue.from_bash(calls[b["tool_use_id"]], out):
                cues[k] += 1
                print(" ", k, "<-", calls[b["tool_use_id"]][:70].replace("\n", " "))
print(n, "bash results;", dict(cues))
