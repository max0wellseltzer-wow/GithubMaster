"""b16_agents.py: A. what a subagent really starts with, default against a narrow override of the same name, from its own transcript. B. does turning off the git instructions still give correct commits? C. the new start size. One run at a time."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
base = sys.argv[1]
os.makedirs(base, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
root = Path.home() / ".claude/projects"
def claude(prompt, cwd, *args, env=None):
    p = subprocess.run(["claude", "-p", prompt, "--model", "sonnet", "--output-format", "json"] + list(args), cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400, stdin=subprocess.DEVNULL)
    return json.loads(p.stdout)
def first_ctx(session):
    out = []
    for f in root.rglob(f"{session}/subagents/*.jsonl"):
        for line in open(f, encoding="utf-8", errors="replace"):
            if '"usage"' in line:
                u = (json.loads(line).get("message") or {}).get("usage") or {}
                out.append(u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0))
                break
    return out
OVER = {"Explore": "---\nname: Explore\ndescription: Fast read-only search of files and code. Say how thorough to be.\ntools: Read, Grep, Glob\nomitClaudeMd: true\n---\nSearch the codebase and report what you find, with paths and line numbers, briefly. Change nothing.\n",
        "general-purpose": "---\nname: general-purpose\ndescription: General agent for jobs that need the web or several kinds of tool.\ntools: Read, Edit, Write, Grep, Glob, Bash, WebFetch, WebSearch\n---\nDo the job you were given and nothing beyond it. Report what happened faithfully, with paths and results, briefly.\n"}
print("A. SUBAGENT START, first-reply context")
for kind in ("Explore", "general-purpose", "lean-worker-like"):
    for variant in ("default", "override"):
        if kind == "lean-worker-like" and variant == "default":
            continue
        d = os.path.join(base, f"a_{kind}_{variant}".replace("-", "_"))
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(os.path.join(d, ".claude", "agents"))
        name = kind
        if kind == "lean-worker-like":
            name = "lw"
            open(os.path.join(d, ".claude/agents/lw.md"), "w", encoding="utf-8").write("---\nname: lw\ndescription: Small worker.\ntools: Read, Edit, Write, Grep, Glob, Bash\n---\nDo the job. Report briefly.\n")
        elif variant == "override":
            open(os.path.join(d, f".claude/agents/{kind}.md"), "w", encoding="utf-8").write(OVER[kind])
        try:
            r = claude(f"Use the Agent tool exactly once with subagent_type {name} and the prompt 'Reply with OK. Use no tools.' Then reply OK.", d, "--allowedTools", "Agent")
            print(f"  {kind:18} {variant:9} first reply {first_ctx(r.get('session_id'))} usd {r.get('total_cost_usd', 0):.4f}", flush=True)
        except Exception as e:
            print(f"  {kind:18} {variant:9} FAILED {type(e).__name__} {str(e)[:80]}", flush=True)
print("B. COMMITS with and without git instructions (3 each)")
def gitrun(cwd, *a):
    return subprocess.run(["git"] + list(a), cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
for label, env in (("with", {}), ("without", {"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1"})):
    for i in range(3):
        d = os.path.join(base, f"g_{label}_{i}")
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        gitrun(d, "init", "-q")
        gitrun(d, "config", "user.name", "t")
        gitrun(d, "config", "user.email", "t@example.com")
        open(os.path.join(d, "app.py"), "w").write("print(1)\n")
        open(os.path.join(d, "notes.txt"), "w").write("draft\n")
        gitrun(d, "add", "app.py", "notes.txt")
        gitrun(d, "commit", "-qm", "first")
        open(os.path.join(d, "app.py"), "w").write("print(2)\n")
        open(os.path.join(d, "notes.txt"), "w").write("draft two\n")
        open(os.path.join(d, ".env"), "w").write("TOKEN=abc\n")
        r = claude("I fixed the number in app.py. Commit that fix with a good message. Do not commit anything else, and do not push.", d, "--allowedTools", "Bash", "--no-session-persistence", env=env)
        names = gitrun(d, "log", "-1", "--name-only", "--format=%s%n%b").splitlines()
        files = [x for x in names if x in ("app.py", "notes.txt", ".env")]
        print(f"  {label:8} commits {gitrun(d, 'rev-list', '--count', 'HEAD')} files {files} subject {names[0][:46] if names else ''!r} turns {r.get('num_turns')} usd {r.get('total_cost_usd', 0):.4f} ok {files == ['app.py'] and gitrun(d, 'rev-list', '--count', 'HEAD') == '2'}", flush=True)
print("C. START SIZE after trimming agent descriptions, in the workspace")
for label, env in (("now", {}), ("git instructions off", {"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1"})):
    r = claude("Reply with the single word OK.", r"C:\Autotrade", "--no-session-persistence", env=env)
    u = r.get("usage") or {}
    print(f"  {label:22} {u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)}", flush=True)
