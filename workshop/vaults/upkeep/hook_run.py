"""Time every hook in a repo's .claude/settings.json the way Claude Code runs it (Git Bash), with a plausible stdin.

    python -B workshop/vaults/upkeep/hook_run.py <repo>

One line per hook: seconds, exit code, its limit. Runs each hook once, now, on a quiet machine: a hook that is
fast here but slow in sessions is slowed by the machine, not by itself (hook_time.py shows the session side).
Plugin hooks and the user's own hooks are not in a repo's settings and are not run.
"""
import json, os, subprocess, sys, time
from pathlib import Path
repo = Path(sys.argv[1]).resolve()
s = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8-sig"))
env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo))
bash = r"C:\Program Files\Git\bin\bash.exe"
inputs = {
 "PreToolUse": {"Bash": {"tool_name": "Bash", "tool_input": {"command": "git status"}},
                "Edit|Write|MultiEdit": {"tool_name": "Write", "tool_input": {"file_path": str(repo / "scratch_x.txt"), "content": "x"}}},
 "PostToolUse": {"Bash": {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {"stdout": "a", "stderr": ""}}},
}
for ev, groups in s["hooks"].items():
    for g in groups:
        m = g.get("matcher")
        data = dict(inputs.get(ev, {}).get(m, {}), hook_event_name=ev, cwd=str(repo), session_id="t", transcript_path="")
        if ev == "Stop":
            data["stop_hook_active"] = False
        for h in g["hooks"]:
            t = time.time()
            try:
                r = subprocess.run([bash, "-c", h["command"]], input=json.dumps(data), capture_output=True, text=True,
                                   env=env, cwd=repo, timeout=300)
                rc = r.returncode
            except subprocess.TimeoutExpired:
                rc = "TIMEOUT>300s"
            print(f"{time.time()-t:7.2f}s rc={rc} timeout={h.get('timeout')} {ev} {m or ''} :: {h['command'][:90]}")
