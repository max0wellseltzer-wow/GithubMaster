"""trim2_live.py: real headless checks of a mod build: start size, Edit with no Read first, a search in a bulk folder.
usage: python -B trim2_live.py <mod folder> <empty workdir> >> ../evidence/trim2_live.txt"""
import json, os, shutil, subprocess, sys

mod, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
claude = shutil.which("claude")
settings = json.dumps({"env": {"CLAUDE_CODE_PLUGIN_DIRS": mod}})
base = [claude, "--output-format", "json", "--no-session-persistence", "--model", "sonnet", "--effort", "medium", "--settings", settings,
        "--allowedTools", "Read,Edit,Write,Grep,Glob,Bash,ToolSearch"]


def run(prompt, turns, cwd):
    out = subprocess.run(base + ["-p", prompt, "--max-turns", str(turns)], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL).stdout
    return json.loads(out)


r = run("Reply with the word ok.", 1, work)
u = r["usage"]
print("start", u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0), "said", r["result"][:20], flush=True)

target = os.path.join(work, "a.txt")
open(target, "w", encoding="utf-8", newline="\n").write("alpha\nmarker_old\nomega\n")
r = run("Use the Edit tool now, with no Read first: in a.txt replace marker_old with marker_new. If the Edit tool refuses, tell me its exact error and stop; do not read the file and do not use Bash.", 6, work)
print("edit no read: file holds marker_new", "marker_new" in open(target, encoding="utf-8").read(), "turns", r.get("num_turns"), "said", r["result"][:300].replace("\n", " "), flush=True)

os.makedirs(os.path.join(work, "data", "stocks"), exist_ok=True)
open(os.path.join(work, "data", "stocks", "x.csv"), "w").write("needle\n")
open(os.path.join(work, ".ignore"), "w").write("data/stocks/\n")
r = run("Use the Glob tool once with pattern data/stocks/* and then tell me exactly what it returned, word for word. Use no other search.", 5, work)
print("bulk glob: turns", r.get("num_turns"), "said", r["result"][:300].replace("\n", " "), flush=True)
