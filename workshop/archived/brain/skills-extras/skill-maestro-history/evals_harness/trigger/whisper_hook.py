"""UserPromptSubmit hook for arm B of trigger_test3: the live whisper hook, wrapped so the harness can prove it fired
and read what it said. Reads the hook JSON from stdin, runs `maestro.py whisper --stdin --no-ledger` on it, prints the
note (which Claude Code attaches to the prompt), and appends one line to the marker file given as argv[1]:
    <unix time>\trc=<code>\t<secs>\t<note, first 300 chars, tabs and newlines as spaces>
"""
import subprocess, sys, time
from pathlib import Path

maestro = Path.home() / ".claude" / "skills" / "skill-maestro" / "maestro.py"
raw = sys.stdin.read()
t0 = time.time()
try:
    r = subprocess.run([sys.executable, "-I", str(maestro), "whisper", "--stdin", "--no-ledger"], input=raw,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=18)
    rc, out = r.returncode, r.stdout
except subprocess.TimeoutExpired:
    rc, out = -9, ""
sys.stdout.write(out)
flat = " ".join(out.split())[:300]
with open(sys.argv[1], "a", encoding="utf-8") as fh:
    fh.write(f"{time.time():.0f}\trc={rc}\t{time.time() - t0:.1f}\t{flat}\n")
