"""ablate.py: remove one thing at a time from a session's start and read the bill. One trivial reply per run, one run at a time.
usage: python -I ablate.py <empty_dir> <out.txt>"""
import json, os, subprocess, sys
empty, out = sys.argv[1], sys.argv[2]
os.makedirs(empty, exist_ok=True)
AT = r"C:\Autotrade"
env0 = {k: v for k, v in os.environ.items()}
env0["MSYS_NO_PATHCONV"] = "1"
RUNS = [
    ("default", [], AT, {}),
    ("default again (does a repeat read cache?)", [], AT, {}),
    ("no tools", ["--tools", ""], AT, {}),
    ("Read only", ["--tools", "Read"], AT, {}),
    ("Read + Bash", ["--tools", "Read,Bash"], AT, {}),
    ("Read + Edit", ["--tools", "Read,Edit"], AT, {}),
    ("Read + Write", ["--tools", "Read,Write"], AT, {}),
    ("Read + Grep", ["--tools", "Read,Grep"], AT, {}),
    ("Read + Glob", ["--tools", "Read,Glob"], AT, {}),
    ("Read + Agent", ["--tools", "Read,Agent"], AT, {}),
    ("Read + Skill", ["--tools", "Read,Skill"], AT, {}),
    ("Read + ToolSearch", ["--tools", "Read,ToolSearch"], AT, {}),
    ("short system prompt, all tools", ["--system-prompt", "x"], AT, {}),
    ("short system prompt, no tools", ["--system-prompt", "x", "--tools", ""], AT, {}),
    ("no dynamic sections", ["--exclude-dynamic-system-prompt-sections"], AT, {}),
    ("no slash commands or skills", ["--disable-slash-commands"], AT, {}),
    ("no MCP", ["--strict-mcp-config"], AT, {}),
    ("no settings files (no hooks)", ["--setting-sources", ""], AT, {}),
    ("no CLAUDE.md", [], AT, {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"}),
    ("empty folder (no project CLAUDE.md, no git)", [], empty, {}),
    ("floor: empty folder, no settings, no tools, short prompt, no CLAUDE.md", ["--setting-sources", "", "--tools", "", "--system-prompt", "x"], empty, {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"}),
]
with open(out, "w", encoding="utf-8") as f:
    for name, args, cwd, env in RUNS:
        cmd = ["claude", "-p", "Reply with the single word OK.", "--model", "opus", "--output-format", "json", "--no-session-persistence"] + args
        try:
            p = subprocess.run(cmd, cwd=cwd, env={**env0, **env}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, stdin=subprocess.DEVNULL)
            r = json.loads(p.stdout)
            u = r.get("usage") or {}
            ctx = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            line = f"{ctx:7} write {u.get('cache_creation_input_tokens',0):7} read {u.get('cache_read_input_tokens',0):7} ${r.get('total_cost_usd',0):.4f} models {list((r.get('modelUsage') or {}).keys())} {name} -> {str(r.get('result'))[:14]!r}"
        except Exception as e:
            line = f"FAILED {name}: {type(e).__name__} {str(e)[:100]}"
        print(line, file=f, flush=True)
