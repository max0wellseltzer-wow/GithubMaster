"""b1_machine.py: how long each hook takes on realistic input, Python start flags, and real tool-call overhead from transcripts."""
import json, os, statistics as st, subprocess, sys, tempfile, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
H = Path.home()
tmp = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
tmp.write(json.dumps({"type": "user", "message": {"role": "user", "content": "hello there"}, "timestamp": "2026-10-31T10:00:00Z"}) + "\n")
tmp.close()
base = {"session_id": "bench", "transcript_path": tmp.name, "cwd": r"C:\Autotrade", "permission_mode": "default"}
P = "python"
def ms(cmd, inp, n=3, env=None):
    v = []
    rc, out = 0, 0
    for _ in range(n):
        t = time.perf_counter()
        p = subprocess.run(cmd, input=json.dumps(inp), capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=r"C:\Autotrade", env=env or {**os.environ, "CLAUDE_PROJECT_DIR": r"C:\Autotrade"}, timeout=120)
        v.append((time.perf_counter() - t) * 1000)
        rc, out = p.returncode, len(p.stdout)
    return int(st.median(v)), int(min(v)), rc, out
print("PYTHON START (ms median, min)")
for flags in ([], ["-S"], ["-I"], ["-I", "-S"], ["-B", "-I", "-S", "-X", "frozen_modules=on"]):
    print("  ", flags, ms([P] + flags + ["-c", "pass"], {}, 5)[:2])
bash = {**base, "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "git status --short"}}
read = {**base, "hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": r"C:\Autotrade\CLAUDE.md"}}
edit = {**base, "hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"file_path": r"C:\Autotrade\tools\usage_meter.py", "old_string": "a", "new_string": "b"}}
prompt = {**base, "hook_event_name": "UserPromptSubmit", "prompt": "hello there"}
stop = {**base, "hook_event_name": "Stop"}
post = {**base, "hook_event_name": "PostToolUse", "tool_name": "Read", "tool_input": {"file_path": r"C:\Autotrade\CLAUDE.md"}, "tool_response": {"content": "x"}}
S = r"C:/Autotrade/skill-library"
T = r"C:/Autotrade/tools/hooks"
U = str(H / ".claude/hooks").replace("\\", "/")
HOOKS = [("pre.py (every tool)", [P, "C:/Autotrade/tv-guard/hooks/pre.py"], bash), ("escape_check (Bash)", [P, S + "/escape-proof/scripts/escape_check.py"], bash),
         ("usage_hooks shell (Bash)", [P, S + "/token-thrift/usage_hooks.py", "shell"], bash), ("judge_bash_guard (Bash)", [P, T + "/judge_bash_guard.py"], bash),
         ("usage_hooks read (Read)", [P, S + "/token-thrift/usage_hooks.py", "read"], read), ("usage_hooks batch (after Read)", [P, S + "/token-thrift/usage_hooks.py", "batch"], post),
         ("type_guard (Edit)", [P, S + "/code-types/type_guard.py", "edit"], edit), ("no_test_weakening (Edit)", [P, T + "/no_test_weakening.py"], edit), ("rule_gate (Edit)", [P, T + "/rule_gate.py"], edit),
         ("compact_warn (prompt)", [P, U + "/compact_warn.py"], prompt), ("topic_switch (prompt)", [P, U + "/topic_switch.py"], prompt), ("turn_log prompt", [P, U + "/turn_log.py", "prompt"], prompt),
         ("handoff_watch (prompt)", [P, U + "/handoff_watch.py"], prompt), ("turn_log stop", [P, U + "/turn_log.py", "stop"], stop)]
print("HOOKS on realistic input: median ms, min ms, exit, stdout bytes")
for name, cmd, inp in HOOKS:
    try:
        print(f"  {name:34}", ms(cmd, inp, 3))
    except Exception as e:
        print(f"  {name:34} FAILED {type(e).__name__}")
print("REAL TOOL CALLS, last 2 days: seconds from tool_use to tool_result, median by tool (main sessions)")
root = H / ".claude/projects"
since = time.time() - 2 * 86400
gaps = defaultdict(list)
TS = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
for f in root.rglob("*.jsonl"):
    if f.stat().st_mtime < since or "subagents" in str(f):
        continue
    open_calls = {}
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "tool_use" not in line and "tool_result" not in line:
                continue
            try:
                row = json.loads(line)
                t = TS(row.get("timestamp", ""))
            except (ValueError, TypeError):
                continue
            if t < since:
                continue
            for b in (row.get("message") or {}).get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    open_calls[b.get("id")] = (b.get("name"), t, (b.get("input") or {}).get("command", "")[:20])
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in open_calls:
                    n, t0, c = open_calls.pop(b["tool_use_id"])
                    gaps[n].append(t - t0)
for n, v in sorted(gaps.items(), key=lambda kv: -len(kv[1]))[:7]:
    v.sort()
    print(f"  {n:12} n {len(v):5}  median {v[len(v)//2]:6.1f}s  p90 {v[int(len(v)*.9)]:6.1f}s  total {sum(v)/3600:5.1f} h")
os.unlink(tmp.name)
