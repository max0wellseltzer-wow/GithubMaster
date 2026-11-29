"""Runs every organ's selftest and the wax check: python -I -B brain/test_organs.py (no pytest needed; exit 1 on a failure)."""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ORGANS = ["spore.py", "benford.py", "ephemera.py", "lot.py", "wax.py", "testament.py", "tune.py", "genome_drift.py"]
fails = 0
for name in ORGANS:
    r = subprocess.run([sys.executable, "-I", "-B", str(HERE / name), "--selftest"], capture_output=True, text=True, encoding="utf8", errors="replace")
    last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    ok = r.returncode == 0 and last.startswith("selftest OK")
    print(("ok   " if ok else "FAIL ") + f"{name:18} {last}")
    if not ok:
        fails += 1
        print(r.stdout[-800:], r.stderr[-800:])
r = subprocess.run([sys.executable, "-I", "-B", str(HERE / "wax.py"), "check"], capture_output=True, text=True, encoding="utf8", errors="replace")
print(("ok   " if r.returncode == 0 else "FAIL ") + f"{'wax check':18} " + (r.stdout.strip().splitlines() or [""])[-1])
fails += r.returncode != 0
print(f"{len(ORGANS) + 1 - fails}/{len(ORGANS) + 1} passed")
sys.exit(1 if fails else 0)
