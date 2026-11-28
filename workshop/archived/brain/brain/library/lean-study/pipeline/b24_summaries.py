"""b24_summaries.py: does a background helper cost hidden agent_summary calls on this PC, and does CLAUDE_CODE_FORK_SUBAGENT=0 stop them?
Replaces b23's design: b23's off arm set CLAUDE_CODE_AGENT_PROGRESS_SUMMARIES=0, which issue 86879 says does nothing interactively, and its
helper made one long blocking call, which the timer skips. Here: a real interactive claude in a hidden ConPTY, no proxy, one background helper
making 6 short Bash calls; the count comes from the engine's own --debug-file log.
usage: B23_PYLIB=<dir with pywinpty> python -B b24_summaries.py <workdir> <default|forkoff> <results.jsonl>
Stops early if free memory falls under 300 MB. Runs the real user settings, so its tool calls add rows to the guard's chain."""
import json
import os
import re
import subprocess
import sys
import time

if os.environ.get("B23_PYLIB"):
    sys.path.insert(0, os.environ["B23_PYLIB"])
from winpty import PtyProcess  # noqa: E402

work, arm, results = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(work, exist_ok=True)
log = os.path.join(work, f"debug_{arm}_{int(time.time())}.log")
FLOOR_MB = 300
WAIT_S = 300
PROMPT = ("Use the Agent tool once with subagent_type lean-worker, in the background. Its whole job: make 6 separate Bash calls, one after another, "
          'each exactly: python -c "import time; time.sleep(20)" . Then report done. Wait for its notification, then reply with the word FINISHED.')


def free_mb():
    out = subprocess.run(["powershell.exe", "-NoProfile", "-Command", "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)"],
                         capture_output=True, text=True, check=False).stdout
    return int(out.strip() or 0)


env = dict(os.environ)
if arm == "forkoff":
    env["CLAUDE_CODE_FORK_SUBAGENT"] = "0"
start_free = free_mb()
p = PtyProcess.spawn(f'claude --model haiku --debug-file "{log}"', cwd=work, env=env, dimensions=(40, 140))
buf = []


def pump():
    import threading

    def rd():
        while True:
            try:
                buf.append(p.read(4096))
            except Exception:  # noqa: BLE001 - the pty closing ends the reader
                break
    threading.Thread(target=rd, daemon=True).start()


pump()
text = lambda: re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", "".join(buf))  # noqa: E731


def send(s):
    p.write(s)
    time.sleep(0.7)
    p.write("\r")


stop = ""
low = start_free
t0 = time.time()
try:
    time.sleep(15)
    for _ in range(4):
        if re.search(r"I ?trust ?this ?folder", text()[-1500:], re.I):
            p.write("\x1b[B")
            time.sleep(1)
            p.write("\r")
            time.sleep(5)
    time.sleep(3)
    send(PROMPT)
    end = time.time() + WAIT_S
    while time.time() < end:
        time.sleep(5)
        tail = text()[-1500:]
        if re.search(r"Do you want|1\. Yes", tail):
            p.write("1")
            time.sleep(0.7)
            p.write("\r")
        low = min(low, free_mb())
        if low < FLOOR_MB:
            stop = f"free memory {low} MB"
            break
        if "FINISHED" in text()[-4000:].replace(PROMPT[-40:], "") and time.time() - t0 > 170:
            break
    send("/exit")
    time.sleep(8)
finally:
    try:
        p.terminate(force=True)
    except Exception as e:  # noqa: BLE001
        print("kill", e)
    lines = open(log, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(log) else []
    forks = sum("[AgentSummary] Forking" in ln for ln in lines)
    skips = sum("[AgentSummary] Skipping" in ln for ln in lines)
    use = [re.search(r"input=(\d+) output=(\d+) cacheRead=(\d+) cacheCreate=(\d+)", ln) for ln in lines if "agent_summary" in ln and "totalUsage" in ln]
    use = [[int(x) for x in m.groups()] for m in use if m]
    row = {"arm": arm, "seconds": round(time.time() - t0), "forks": forks, "skips": skips, "calls_with_usage": len(use), "usage": use,
           "log_lines": len(lines), "free_start": start_free, "free_low": low, "stop": stop, "saw_finished": "FINISHED" in text()[-4000:], "log": log}
    with open(results, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row))
