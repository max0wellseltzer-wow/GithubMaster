"""Does watch.ci, installed in a fresh clone at the red commit, print its line at SessionStart? And how long does it take."""
import json, shutil, subprocess, sys, time
from pathlib import Path
G = Path("/home/user/GithubMaster"); wt = Path("/tmp/hk")
shutil.rmtree(wt, ignore_errors=True)
subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(G), str(wt)], check=True)
subprocess.run(["git", "-C", str(wt), "checkout", "-q", "--detach", sys.argv[1]], check=True)
subprocess.run(["git", "-C", str(wt), "remote", "set-url", "origin", "https://github.com/max0wellseltzer-wow/GithubMaster"], check=True)
shutil.rmtree(wt / ".claude", ignore_errors=True)
subprocess.run([sys.executable, "-B", str(G / "loadout/kits/watch/watch/watch.ci/install.py"), str(wt)], check=True, capture_output=True)
hooks = json.loads((wt / ".claude/settings.json").read_text())["hooks"]["SessionStart"]
cmd = [h["command"] for m in hooks for h in m["hooks"] if "watch_ci" in h["command"]][0]
print("command:", cmd)
for n in range(2):
    t = time.time()
    p = subprocess.run(cmd, shell=True, cwd=wt, input=json.dumps({"cwd": str(wt), "hook_event_name": "SessionStart",
                       "source": "startup"}), capture_output=True, text=True, env={**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(wt)})
    print(f"run {n + 1}: {time.time() - t:.2f}s rc={p.returncode} out={p.stdout[:400]!r} err={p.stderr[:200]!r}")
shutil.rmtree(wt, ignore_errors=True)
