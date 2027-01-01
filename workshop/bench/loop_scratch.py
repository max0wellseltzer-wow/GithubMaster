"""A blindGHM selftest, whole, over and over beside a load."""
import subprocess, sys, time
page, rounds, load = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
burn = [subprocess.Popen([sys.executable, "-c", "while 1: pass"]) for _ in range(load)]
bad, began = 0, time.time()
try:
    for n in range(rounds):
        t = time.time(); done = subprocess.run([sys.executable, "-B", page, "--selftest"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        bad += bool(done.returncode); print(f"round {n}: {time.time() - t:.0f} s {'FAILED' if done.returncode else 'ok'} {(done.stdout + done.stderr).strip()[-700:] if done.returncode else ''}", flush=True)
        if time.time() - began > 1300: print("time is up"); break
finally:
    for one in burn: one.kill()
print(f"LOOP {page}: {bad} of {n + 1} rounds failed")
