"""trim_start.py: billed start size today, plain against the lab mod with trim, one trivial headless turn each, Sonnet medium as the bench runs it.
usage: python -B trim_start.py <empty workdir> >> ../evidence/trim_start.txt"""
import json, os, shutil, subprocess, sys

work = sys.argv[1]
os.makedirs(work, exist_ok=True)
LAB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "texts", "lean-study", "mod_lab")
settings = json.dumps({"env": {"CLAUDE_CODE_PLUGIN_DIRS": LAB}})
claude = shutil.which("claude")
base = [claude, "-p", "Reply with the word ok.", "--output-format", "json", "--no-session-persistence", "--max-turns", "1", "--model", "sonnet", "--effort", "medium"]
for name, extra in (("plain", []), ("trim", ["--settings", settings]), ("plain", []), ("trim", ["--settings", settings])):
    out = subprocess.run(base + extra, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL).stdout
    r = json.loads(out)
    u = r.get("usage") or {}
    size = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    print(name, "start", size, "write", u.get("cache_creation_input_tokens", 0), "read", u.get("cache_read_input_tokens", 0), "usd", round(r.get("total_cost_usd", 0), 4), flush=True)
