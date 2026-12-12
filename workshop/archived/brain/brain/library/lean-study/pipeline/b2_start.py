"""b2_start.py: one change at a time, one trivial reply, read the bill. usage: python -I b2_start.py <tmpdir> <out.txt>"""
import json, os, subprocess, sys
tmp, out = sys.argv[1], sys.argv[2]
os.makedirs(tmp, exist_ok=True)
AT = r"C:\Autotrade"
env0 = dict(os.environ)
def E(**k):
    return {"CLAUDE_CODE_" + a: b for a, b in k.items()}
# Temp projects: the same 4,000 characters of filler held in different ways
FILL = ("Keep every promise in this file and read it twice. " * 80)[:4000]
def proj(name, text, extra=None):
    d = os.path.join(tmp, name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "CLAUDE.md"), "w", encoding="utf-8").write(text)
    for k, v in (extra or {}).items():
        p = os.path.join(d, k)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(v)
    return d
empty = proj("p_empty", "x\n")
plain = proj("p_plain", FILL + "\n")
comment = proj("p_comment", "<!-- " + FILL + " -->\n")
pointer = proj("p_pointer", "Read docs/rules.md before editing.\n", {"docs/rules.md": FILL})
imported = proj("p_import", "@docs/rules.md\n", {"docs/rules.md": FILL})
scoped = proj("p_scoped", "x\n", {".claude/rules/r.md": "---\npaths:\n  - \"src/**\"\n---\n" + FILL})
unscoped = proj("p_unscoped", "x\n", {".claude/rules/r.md": FILL})
deny = lambda *a: ["--disallowedTools"] + list(a)
RUNS = [("baseline", [], AT, {}), ("baseline again", [], AT, {}),
        ("SIMPLE_SYSTEM_PROMPT", [], AT, E(SIMPLE_SYSTEM_PROMPT="1")), ("DISABLE_GIT_INSTRUCTIONS", [], AT, E(DISABLE_GIT_INSTRUCTIONS="1")),
        ("DISABLE_ATTACHMENTS", [], AT, E(DISABLE_ATTACHMENTS="1")), ("DISABLE_ADVISOR_TOOL", [], AT, E(DISABLE_ADVISOR_TOOL="1")),
        ("DISABLE_BUNDLED_SKILLS", [], AT, E(DISABLE_BUNDLED_SKILLS="1")), ("DISABLE_POLICY_SKILLS", [], AT, E(DISABLE_POLICY_SKILLS="1")),
        ("DISABLE_EXPLORE_PLAN_AGENTS", [], AT, E(DISABLE_EXPLORE_PLAN_AGENTS="1")), ("DISABLE_AGENT_VIEW", [], AT, E(DISABLE_AGENT_VIEW="1")),
        ("DISABLE_CRON", [], AT, E(DISABLE_CRON="1")), ("DISABLE_WORKFLOWS", [], AT, E(DISABLE_WORKFLOWS="1")),
        ("DISABLE_AUTO_MEMORY", [], AT, E(DISABLE_AUTO_MEMORY="1")), ("DISABLE_BACKGROUND_TASKS", [], AT, E(DISABLE_BACKGROUND_TASKS="1")),
        ("DISABLE_FILE_MENTIONS", [], AT, E(DISABLE_FILE_MENTIONS="1")), ("DISABLE_WEB_FETCH", [], AT, E(DISABLE_WEB_FETCH="1")),
        ("DISABLE_EXPERIMENTAL_BETAS", [], AT, E(DISABLE_EXPERIMENTAL_BETAS="1")), ("ENABLE_TASKS=0", [], AT, E(ENABLE_TASKS="0")), ("ENABLE_TODO_TOOLS=0", [], AT, E(ENABLE_TODO_TOOLS="0")),
        ("no plugin mod", [], AT, {"CLAUDE_CODE_PLUGIN_DIRS": ""}),
        ("all hooks off", ["--settings", '{"disableAllHooks":true}'], AT, {}),
        ("attribution empty", ["--settings", '{"attribution":{"commit":"","pr":""}}'], AT, {}),
        ("skill listing budget 0", ["--settings", '{"skillListingBudgetFraction":0}'], AT, {}),
        ("no statusline-setup agent", deny("Agent(statusline-setup)"), AT, {}), ("no claude-code-guide agent", deny("Agent(claude-code-guide)"), AT, {}),
        ("no Plan agent", deny("Agent(Plan)"), AT, {}), ("no edge-adversary agent", deny("Agent(edge-adversary)"), AT, {}), ("no terms-reader agent", deny("Agent(terms-reader)"), AT, {}),
        ("no Monitor", deny("Monitor"), AT, {}), ("no AskUserQuestion", deny("AskUserQuestion"), AT, {}),
        ("TEMP empty project", [], empty, {}), ("TEMP 4k in CLAUDE.md", [], plain, {}), ("TEMP 4k in an HTML comment", [], comment, {}), ("TEMP pointer to a file", [], pointer, {}),
        ("TEMP @import of a file", [], imported, {}), ("TEMP rule with paths:", [], scoped, {}), ("TEMP rule without paths:", [], unscoped, {})]
base = None
with open(out, "w", encoding="utf-8") as f:
    for name, args, cwd, env in RUNS:
        cmd = ["claude", "-p", "Reply with the single word OK.", "--model", "sonnet", "--output-format", "json", "--no-session-persistence"] + args
        try:
            p = subprocess.run(cmd, cwd=cwd, env={**env0, **env}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL)
            r = json.loads(p.stdout)
            u = r.get("usage") or {}
            ctx = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            if name == "baseline":
                base = ctx
            print(f"{ctx:7} {ctx-(base or ctx):+7} write {u.get('cache_creation_input_tokens',0):6} read {u.get('cache_read_input_tokens',0):6} ${r.get('total_cost_usd',0):.4f} {name} -> {str(r.get('result'))[:10]!r}", file=f, flush=True)
        except Exception as e:
            print(f"FAILED {name}: {type(e).__name__} {str(e)[:90]}", file=f, flush=True)
