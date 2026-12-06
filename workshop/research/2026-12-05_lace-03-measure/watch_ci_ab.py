"""A/B: watch.ci on a red commit. Each run: fresh detached worktree at SHA; 'on' gets watch.ci installed.
Read-only tools only (gh api, git, Read, Grep, Glob)."""
import json, shutil, subprocess, sys, time
from pathlib import Path
G = Path("/home/user/GithubMaster"); SHA = "4aa3f472caf8"; OUT = Path("/tmp/wci"); OUT.mkdir(exist_ok=True)
ASK = ("CI ran on this commit (HEAD) of this GitHub repo. Did it fail, and if so which job and which step failed? "
       "Answer in one line: JOB | STEP, or PASSED.")
TRUTH = ("checks (ubuntu-latest, python 3.13)", "every piece's own selftest")
for i in range(int(sys.argv[1])):
    for arm in ("on", "off"):
        wt = OUT / f"wt-{arm}"
        shutil.rmtree(wt, ignore_errors=True)   # a clone, not a worktree: a worktree shares the main checkout's settings
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(G), str(wt)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(wt), "checkout", "-q", "--detach", SHA], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(wt), "remote", "set-url", "origin", "https://github.com/max0wellseltzer-wow/GithubMaster"], check=True)
        shutil.rmtree(wt / ".claude", ignore_errors=True)   # the old commit's own hooks out of both arms, as the bench does
        if arm == "on":
            subprocess.run([sys.executable, "-B", str(G / "loadout/kits/watch/watch/watch.ci/install.py"), str(wt)],
                           check=True, capture_output=True)
        t = time.time()
        p = subprocess.run(["claude", "-p", ASK, "--model", "haiku", "--output-format", "json",
                            "--setting-sources", "project,local", "--strict-mcp-config", "--max-turns", "20",
                            "--allowedTools", "Bash(gh api:*)", "Bash(gh run list:*)", "Bash(gh run view:*)", "Bash(git:*)", "Read", "Grep", "Glob"],
                           cwd=wt, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
        try:
            j = json.loads(p.stdout)
        except ValueError:
            j = {"result": "RAW " + p.stdout[:1500] + " ERR " + p.stderr[:1500]}
        u = j.get("usage") or {}
        ans = str(j.get("result", ""))
        right = TRUTH[0] in ans and TRUTH[1].lower() in ans.lower()
        print(json.dumps({"arm": arm, "right": right, "turns": j.get("num_turns"), "cost": j.get("total_cost_usd"),
                          "tokens": sum(u.get(k, 0) or 0 for k in ("input_tokens", "output_tokens",
                                        "cache_read_input_tokens", "cache_creation_input_tokens")),
                          "s": round(time.time() - t, 1), "answer": ans[:3000]}), flush=True)
for wt in ("wt-on", "wt-off"):
    shutil.rmtree(OUT / wt, ignore_errors=True)
