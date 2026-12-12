"""SessionStart hook for arm B of the trigger test: print `maestro.py note` (so the session sees it) and append a
line to the marker file given as argv[1] (so the harness can prove the hook fired)."""
import subprocess, sys, time
from pathlib import Path

maestro = Path.home() / ".claude" / "skills" / "skill-maestro" / "maestro.py"
r = subprocess.run([sys.executable, "-I", str(maestro), "note"], capture_output=True, text=True, encoding="utf-8",
                   errors="replace", timeout=8)
sys.stdout.write(r.stdout)
with open(sys.argv[1], "a", encoding="utf-8") as fh:
    fh.write(f"{time.time():.0f} rc={r.returncode}\n")
