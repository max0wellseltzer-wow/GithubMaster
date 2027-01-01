"""Does Git's sh on Windows share its /tmp, and warn once the folder is gone?"""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
env = lambda at: {**os.environ, "TEMP": str(at), "TMP": str(at)}
say = lambda at: subprocess.run(["sh", "-c", "cygpath -w /tmp"], env=env(at), capture_output=True, text=True)
base = Path(tempfile.mkdtemp())
def case(name, keep):
    a, b = base / (name + "-a"), base / (name + "-b")
    a.mkdir(); b.mkdir()
    first = subprocess.Popen(["sh", "-c", "sleep 6" if keep else "true"], env=env(a)); time.sleep(1.5)
    with_a = say(b)
    shutil.rmtree(a, ignore_errors=True)
    got = [say(b) for _ in range(3)]
    print(name, "| a gone:", not a.exists(), "| /tmp before:", with_a.stdout.strip()[-12:], "| after:", [(g.stdout.strip()[-12:], g.stderr.strip()) for g in got], flush=True)
    first.wait(); time.sleep(1)
case("first-still-runs", True); case("first-has-ended", False)
plain = subprocess.run(["sh", "-c", "cygpath -w /tmp"], capture_output=True, text=True); print("machine's own:", plain.stdout.strip(), plain.stderr.strip())
