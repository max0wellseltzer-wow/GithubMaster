"""Wave 7: many arms x 3 tasks, headless. python bench.py RUNS [arm,arm...]  (skips runs already on disk)."""
import json, os, re, subprocess, sys, concurrent.futures as cf
S = os.path.dirname(os.path.abspath(__file__)); R = S + "/runs"; os.makedirs(R, exist_ok=True)
CWD = "/home/user/GithubMaster"; PROT = "/home/user/brain/protocols/harnesses/start/"
truth1 = int(subprocess.run("grep -rl --include=*.py 'settings_merge.merge(' loadout | wc -l", shell=True, cwd=CWD,
                            capture_output=True, text=True).stdout)
P3 = frozenset({"tools.lean", "compact.window", "subagents.lean"})
T2OK = {("14", P3), ("15", P3 | {"run.lean"})}       # the repo before / after lean-long gained run.lean (06:05)
TASKS = {
 "t1": ("How many Python files under loadout/ contain the text settings_merge.merge( ? Reply with only the number.",
        lambda a: re.findall(r"\d+", a)[-1:] in (["56"], ["57"])),   # 57 once the 06:11 merge landed
 "t2": ("Open loadout/presets/lean-long.json and take its list of pieces. For each piece, find its folder under "
        "loadout/kits/ and read the docstring at the top of its install.py. Reply with only two lines: N=<number of "
        "pieces> and P=<comma-separated names of the pieces whose docstring states a measured percentage, i.e. a "
        "number followed by %>.",
        lambda a: (lambda n, m: m is not None and n is not None and (n.group(1), frozenset(x.strip(" .`*") for x in
        m.group(1).split(","))) in T2OK)(re.search(r"N\s*=\s*\**(\d+)", a), re.search(r"P\s*=\s*([^\n]+)", a))),
 "t3": ("In loadout/kits/budget/budget.fresh/fresh_start.py, what price multiplier does it use for a 1-hour cache "
        "write? Reply with only the number.", lambda a: [n for n in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", a) if n != "1"][-1:] in (["2"], ["2.0"])),
 "t4": ("Of the pieces listed in loadout/presets/lean-long.json, which one has the longest docstring at the top of "
        "its install.py (under loadout/kits/<kit>/<piece>/)? Reply with only the piece name.",
        lambda a: a.strip(" .`*\n") == "compact.window"),
 "t5": ("In loadout/kits/graphify/graphify.base/graph_fresh.py, what does keep() return when holds_repos() is true? "
        "Reply with only the returned value as a Python literal.",
        lambda a: a.strip(" .`*\n") in ('""', "''") or "empty string" in a.lower()),
}
TASKS_FINAL = ("t1", "t2", "t3", "t4", "t5")
txt = lambda f: open(f, encoding="utf-8").read()
TERSE = "Reply in as few words as possible. No preamble, no explanation, no closing summary."
BATCH = ("Plan every read before the first tool call; put independent tool calls in one message; stop the moment "
         "the answer is known.")
ONECMD = "Answer with one Bash command whenever one command can settle it (grep -c, wc, sed -n, python -c)."
WCGATE = "Before reading a file, check its size with wc -c; read a file over 4 KB only by grep or line range."
MINSYS = ("You are a coding agent working in a git repository (the current directory). Use the tools to find the "
          "answer, never guess. Be brief.")
LAYER0 = txt(PROT + "kernel.md").split("LAYER 1")[0][-1500:] if "LAYER 1" in txt(PROT + "kernel.md") else ""
NOMCP = ["--strict-mcp-config"]
EXTRA_DENY = ["ListConnectors", "ListMcpResourcesTool", "ListPlugins", "ListSkills", "McpTaskCheck", "ReadMcpResourceDirTool",
              "ReadMcpResourceTool", "ReadNotifications", "SearchMcpRegistry", "SearchPlugins", "SearchSkills", "SendUserFile",
              "ShowOnboardingRolePicker", "SuggestConnectors", "SuggestPluginInstall", "SuggestSkills", "Monitor", "WebSearch",
              "ListAgents", "SendMessage"]; LEAN3 = ["--tools", "Bash,Read,Grep,Glob"]
ARMS_E_FLAGS = ["--setting-sources", "", "--system-prompt", MINSYS + " " + TERSE + " " + ONECMD, "--tools", "Bash",
                "--strict-mcp-config", "--disable-slash-commands"]
sys.path.insert(0, "/home/user/GithubMaster/loadout/kits/run/run.lean"); sys.path.insert(0, "/home/user/GithubMaster/loadout/kits/budget/budget.lean")
import leanp as _lp, lean_p as _l4
from pathlib import Path as _P
LEANP = _lp.command("X", _P(CWD))[7:]          # its flags after: claude -p X --model haiku --output-format json
LEANP4 = _l4.command("X", [])[3:]               # its flags after: claude -p X
ARMS = {  # name: (flags, env)
 "default": ([], {}),
 "nohooks": (["--setting-sources", ""], {}),
 "terse": (["--append-system-prompt", TERSE], {}),
 "batch": (["--append-system-prompt", BATCH], {}),
 "onecmd": (["--append-system-prompt", ONECMD], {}),
 "wcgate": (["--append-system-prompt", WCGATE], {}),
 "kernel": (["--append-system-prompt-file", PROT + "kernel.md"], {}),
 "spark": (["--append-system-prompt-file", PROT + "spark.md"], {}),
 "layer0": (["--append-system-prompt", LAYER0], {}),
 "bashonly": (["--tools", "Bash"], {}),
 "lean3": (LEAN3, {}),
 "nobash": (["--tools", "Read,Grep,Glob"], {}),
 "nomcp": (NOMCP, {}),
 "noslash": (["--disable-slash-commands"], {}),
 "nodyn": (["--exclude-dynamic-system-prompt-sections"], {}),
 "effortlow": (["--effort", "low"], {}),
 "nothink": ([], {"MAX_THINKING_TOKENS": "0"}),
 "minsys": (["--system-prompt", MINSYS], {}),
 "minsys_bash": (["--system-prompt", MINSYS, "--tools", "Bash"], {}),
 "stackA": (LEAN3 + NOMCP + ["--disable-slash-commands", "--exclude-dynamic-system-prompt-sections",
            "--append-system-prompt", TERSE + " " + BATCH], {}),
 "stackB": (["--system-prompt", MINSYS + " " + TERSE + " " + ONECMD, "--tools", "Bash"] + NOMCP +
            ["--disable-slash-commands", "--effort", "low"], {}),
 "stackC": (["--system-prompt", MINSYS + " " + TERSE + " " + BATCH, "--tools", "Bash,Read,Grep,Glob"] + NOMCP +
            ["--disable-slash-commands"], {}),
 "cross": (LEAN3 + NOMCP + ["--disable-slash-commands", "--append-system-prompt", LAYER0 + "\n" + TERSE + " " +
           WCGATE + " " + ONECMD], {}),
 "sonnet_default": (["--model", "sonnet"], {}),
 "sonnet_stackB": (["--model", "sonnet", "--system-prompt", MINSYS + " " + TERSE + " " + ONECMD, "--tools", "Bash"]
                   + NOMCP + ["--disable-slash-commands", "--effort", "low"], {}),
 "localonly": (["--setting-sources", "local"], {}),
 "projectonly": (["--setting-sources", "project"], {}),
 "nohooks_nomcp": (["--setting-sources", ""] + NOMCP, {}),
 "stackD": (["--setting-sources", "local"] + LEAN3 + NOMCP + ["--disable-slash-commands", "--append-system-prompt", TERSE], {}),
 "stackE": (["--setting-sources", "", "--system-prompt", MINSYS + " " + TERSE + " " + ONECMD, "--tools", "Bash"] + NOMCP +
            ["--disable-slash-commands"], {}),
 "stackF": (["--setting-sources", ""] + LEAN3 + NOMCP + ["--disable-slash-commands", "--exclude-dynamic-system-prompt-sections"], {}),
 "E_defsys": (["--setting-sources", "", "--tools", "Bash"] + NOMCP + ["--disable-slash-commands",
              "--append-system-prompt", TERSE + " " + ONECMD], {}),
 "F_terse": (["--setting-sources", ""] + LEAN3 + NOMCP + ["--disable-slash-commands",
             "--exclude-dynamic-system-prompt-sections", "--append-system-prompt", TERSE], {}),
 "E_kernel": (["--setting-sources", "", "--system-prompt", MINSYS + " " + TERSE + " " + ONECMD + "\n" + LAYER0,
              "--tools", "Bash"] + NOMCP + ["--disable-slash-commands"], {}),
 "E_lean3": (["--setting-sources", "", "--system-prompt", MINSYS + " " + TERSE, "--tools", "Bash,Read,Grep,Glob"]
             + NOMCP + ["--disable-slash-commands"], {}),
 "sonnet_E": (["--model", "sonnet", "--setting-sources", "", "--system-prompt", MINSYS + " " + TERSE + " " + ONECMD,
              "--tools", "Bash"] + NOMCP + ["--disable-slash-commands"], {}),
 "sonnet_F": (["--model", "sonnet", "--setting-sources", ""] + LEAN3 + NOMCP + ["--disable-slash-commands",
              "--exclude-dynamic-system-prompt-sections"], {}),
 "S_skills0": (["--settings", json.dumps({"skillListingBudgetFraction": 0})], {}),
 "S_bundled": ([], {"CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1", "CLAUDE_CODE_DISABLE_CLAUDE_API_SKILL": "1"}),
 "S_deny": (["--settings", json.dumps({"permissions": {"deny": EXTRA_DENY}})], {}),
 "S_nohooks": (["--settings", json.dumps({"disableAllHooks": True})], {}),
 "S_stack": (["--settings", json.dumps({"skillListingBudgetFraction": 0, "permissions": {"deny": EXTRA_DENY},
             "disableAllHooks": True})], {"CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1"}),
 "S_stack_hooks": (["--settings", json.dumps({"skillListingBudgetFraction": 0, "permissions": {"deny": EXTRA_DENY}})],
                   {"CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1"}),
 "E_lowthink": (ARMS_E_FLAGS + ["--effort", "low"], {"CLAUDE_CODE_DISABLE_THINKING": "1"}),
 "leanp": (LEANP, {}),
 "lean_p4": (LEANP4, {"CLAUDE_CODE_DISABLE_THINKING": "1"}),
}


def one(arm, task, i):
    out = f"{R}/{arm}.{task}.{i}.json"
    if os.path.exists(out): return
    flags, env = ARMS[arm]
    model = [] if "--model" in flags else ["--model", "haiku"]
    cmd = ["claude", "-p", TASKS[task][0], "--output-format", "json", "--permission-mode", "bypassPermissions",
           "--max-turns", "25"] + model + flags
    try:
        p = subprocess.run(cmd, cwd=CWD, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600,
                           env={**os.environ, **env})
        body = p.stdout if p.stdout.strip().startswith("{") else json.dumps({"error": (p.stdout + p.stderr)[-600:]})
    except subprocess.TimeoutExpired:
        body = json.dumps({"error": "timeout"})
    open(out, "w").write(body)


if __name__ == "__main__":
    runs = int(sys.argv[1]); arms = sys.argv[2].split(",") if len(sys.argv) > 2 else list(ARMS)
    tasks = TASKS_FINAL if os.environ.get("FINAL") else ("t1", "t2", "t3")
    jobs = [(a, t, i) for i in range(runs) for a in arms for t in tasks]
    with cf.ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: one(*j), jobs))
    print("done", len(jobs), "truth1", truth1)
