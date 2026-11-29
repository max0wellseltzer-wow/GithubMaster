"""Run the skill-maestro WHISPER only when the prompt mentions skill-maestro (Max, 2026-10-26).

UserPromptSubmit hook: reads the hook JSON on stdin; if the prompt says "maestro", passes it to
`maestro.py whisper --stdin --no-ledger` and relays its output; otherwise prints nothing.
"""
import json
import re
import subprocess
import sys

MAESTRO = "C:/Users/Max/.claude/skills/skill-maestro/maestro.py"

raw = sys.stdin.buffer.read()
try:
    prompt = json.loads(raw.decode("utf-8-sig", "replace")).get("prompt", "")
except (ValueError, AttributeError):
    prompt = ""
if not re.search(r"maestro", prompt, re.IGNORECASE):
    sys.exit(0)
out = subprocess.run([sys.executable, MAESTRO, "whisper", "--stdin", "--no-ledger"], input=raw,
                     capture_output=True, timeout=18)
sys.stdout.buffer.write(out.stdout)
sys.stderr.buffer.write(out.stderr)
sys.exit(out.returncode)
