"""Read-only: per hook, how long it ran and how often it timed out, from session transcripts.

    python -I -B hook_time.py <days back> <project folder prefix> [<prefix> ...]

A transcript records a hook run only when the run left something to record (output, an error, a timeout),
so a hook that answers silently is not counted here: these are lower bounds.
"""
import collections
import json
import pathlib
import re
import sys
import time

DAYS, PREFIXES = float(sys.argv[1]), sys.argv[2:]
BASE = pathlib.Path.home() / ".claude" / "projects"


def who(command: str) -> str:
    low = command.lower()
    if "token-optimizer" in low or "python-launcher" in low or "hooks/run.py" in low:
        return "plugin token-optimizer"
    if "te-hook" in low:
        return "plugin tokeneconomizer"
    if "run-hook.cmd" in low:
        return "plugin superpowers"
    if "caveman" in low:
        return "plugin caveman"
    if "ruflo" in low:
        return "plugin ruflo"
    if "escape_check" in low or "turn_log" in low:
        return "Max's own (escape_check, turn_log)"
    if low.strip() == "rtk hook claude":
        return "rtk hook claude"
    if "claude_project_dir" in low or "doctorghm" in low:
        return "GithubMaster " + (re.findall(r"([\w+.]+\.py)", command) or ["?"])[-1]
    if low.startswith("command hook"):
        return "(name not recorded)"
    return "other: " + command[-40:]


stat = collections.defaultdict(lambda: [0, 0, 0, 0, set()])      # runs, ms, timed out, chars put in context, sessions
tools = sessions = 0
since = time.time() - DAYS * 86400
for folder in sorted(BASE.iterdir()):
    if not any(folder.name.startswith(prefix) for prefix in PREFIXES):
        continue
    for path in folder.rglob("*.jsonl"):
        if path.stat().st_mtime < since:
            continue
        sessions += 1
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"tool_use"' not in line and '"hook' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
                if entry.get("type") == "assistant":
                    tools += sum(1 for block in message.get("content") or [] if isinstance(block, dict) and block.get("type") == "tool_use")
                att = entry.get("attachment") if isinstance(entry.get("attachment"), dict) else None
                if not att or "hook" not in str(att.get("type", "")) or "command" not in att:
                    continue
                text = att.get("content") or att.get("stdout") or ""
                name = who(str(att["command"]))
                if name == "(name not recorded)":      # told apart by what the run left: its time limit, or what it printed
                    limit = att.get("timeoutMs")
                    name += (f" timed out at {int(limit) // 1000}s" if att.get("timedOut") and limit else
                             " prints {}" if isinstance(text, str) and text.strip() == "{}" else
                             " prints nothing" if not text else " prints text")
                row = stat[(name, str(att.get("hookEvent")))]
                row[0] += 1
                row[1] += int(att.get("durationMs") or 0)
                row[2] += bool(att.get("timedOut"))
                row[3] += len(text if isinstance(text, str) else json.dumps(text))
                row[4].add(path.name)

print(f"transcripts read: {sessions} (changed in the last {DAYS:g} days; folders starting {', '.join(PREFIXES)})")
print(f"tool calls in them: {tools}")
print(f"{'hook':44} {'event':19} {'runs':>6} {'hours':>6} {'s/run':>6} {'timed out':>9} {'chars out':>10} {'sessions':>8}")
for (name, event), (runs, ms, out, chars, seen) in sorted(stat.items(), key=lambda item: -item[1][1])[:34]:
    print(f"{name[:44]:44} {event[:19]:19} {runs:>6} {ms / 3.6e6:>6.2f} {ms / 1000 / runs:>6.1f} {out:>9} {chars:>10} {len(seen):>8}")
total = sum(row[1] for row in stat.values())
print(f"all recorded hook runs: {sum(row[0] for row in stat.values())}, {total / 3.6e6:.1f} hours, "
      f"{sum(row[2] for row in stat.values())} timed out, {total / 1000 / max(tools, 1):.1f} s of hook time per tool call")
by = collections.Counter()
for (name, _), row in stat.items():
    by[name.split(" ")[0] + " " + name.split(" ")[1] if name.startswith("plugin") else name.split(" ")[0]] += row[1]
print("hours by source: " + ", ".join(f"{name} {ms / 3.6e6:.1f}" for name, ms in by.most_common()))
