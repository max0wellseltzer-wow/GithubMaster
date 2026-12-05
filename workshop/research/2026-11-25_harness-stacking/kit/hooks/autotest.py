"""PostToolUse Edit|Write: run the tests and hand the model a short result, so it needs no separate test turn."""
import json, os, subprocess, sys
ev = json.load(sys.stdin)
ev = ev if isinstance(ev, dict) else {}
root = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
ti = ev.get("tool_input")
f = str((ti if isinstance(ti, dict) else {}).get("file_path", ""))
if not f.endswith(".py") or not os.path.isdir(os.path.join(root, "tests")): sys.exit(0)
try:
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider"], cwd=root,
                       capture_output=True, text=True, timeout=60)
except subprocess.TimeoutExpired:
    sys.exit(0)
lines = [l for l in p.stdout.splitlines() if l.strip()]
keep = [l for l in lines if l.startswith(("FAILED", "ERROR", "E ")) or "Error" in l or "assert" in l][:12] + lines[-1:]
msg = "autotest after this edit (`python -m pytest -q`): " + " | ".join(keep)[:1500]
print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
