"""Start-context layers that stack on any arm: `PRESET:layer:layer` (e.g. lean-bone:atlas:ledger, bare:ledger).
Each layer adds a SessionStart hook (its stdout becomes start context) in .claude/settings.local.json."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, "/home/user/GithubMaster/workshop/bench")

ATLAS = r'''import ast, subprocess, sys
files = subprocess.run(["git", "ls-files", "*.py"], capture_output=True, text=True).stdout.split()
files = [f for f in files if "/tests/" not in "/" + f and not f.split("/")[-1].startswith("test")]
out, cap = [], int(sys.argv[1]) if len(sys.argv) > 1 else 6000
for f in files:
    try:
        tree = ast.parse(open(f, encoding="utf-8", errors="replace").read())
    except Exception:
        continue
    names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))]
    out.append(f + (": " + " ".join(names[:12]) + (" ..." if len(names) > 12 else "") if names else ""))
text = "\n".join(out)
if len(text) > cap:   # big repo: folders with file counts instead of every file
    from collections import Counter
    c = Counter("/".join(f.split("/")[:2]) for f in files)
    text = "\n".join(f"{d}/ ({n} py files)" for d, n in sorted(c.items()))[:cap]
print("REPO ATLAS (top-level defs per file; use it to go straight to the right file):\n" + text)
'''

LEDGER = r'''import os
p = os.path.join(".claude", "LEDGER.md")
print("LEDGER: every owner ruling, decision, correction and open item goes word for word into .claude/LEDGER.md the "
      "moment you learn it (newest correction replaces the old line, say was/now). It is shown to every later session.")
if os.path.exists(p):
    print("--- .claude/LEDGER.md ---\n" + open(p, encoding="utf-8").read()[-6000:])
'''

PROOF = r'''print("PROOF: before editing, reproduce: find or write the failing test/command and run it (red). After the edit run the "
      "same command (green) and the nearest existing tests. Claim only what a command you ran shows.")'''

BRIEF = r'''print("WORK: find before you open (one search, then read by line range). Batch independent calls in one reply. "
      "No recap or narration. Claim only what a line you read or a command you ran shows.")'''

RECAP = r'''import subprocess
log = subprocess.run(["git", "log", "--oneline", "-8"], capture_output=True, text=True).stdout
st = subprocess.run(["git", "status", "--short"], capture_output=True, text=True).stdout.splitlines()
print("RECAP (where things stand):\n" + log + ("uncommitted:\n" + "\n".join(st[:30]) if st else "clean tree"))'''

LAYERS = {"atlas": ATLAS, "ledger": LEDGER, "proof": PROOF, "brief": BRIEF, "recap": RECAP}
# Layers that are settings, not hooks. slim: hide every tool but the core six (their definitions are most of bare's start).
SLIM_DENY = ["NotebookEdit", "CronCreate", "CronDelete", "CronList", "ScheduleWakeup", "RemoteTrigger", "PushNotification", "DesignSync", "Artifact", "ArtifactComments", "ArtifactData", "Workflow", "ReportFindings", "EnterWorktree", "ExitWorktree", "SendFeedback", "BashOutput", "KillShell", "LSP", "ListAgents", "ListConnectors", "ListMcpResourcesTool", "ListPlugins", "ListSkills", "McpTaskCheck", "McpTaskResumePolling", "McpTaskShowQuestion", "Monitor", "NotebookRead", "ReadMcpResourceDirTool", "ReadMcpResourceTool", "ReadNotifications", "SearchMcpRegistry", "SearchPlugins", "SearchSkills", "SendMessage", "SendUserFile", "ShowOnboardingRolePicker", "Skill", "SuggestConnectors", "SuggestPluginInstall", "SuggestSkills", "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "WebFetch", "WebSearch"]


def apply(arm: str, copy: Path):
    base, *layers = arm.split(":")
    if base != "bare":
        import benchGHM
        benchGHM.apply_arm(base, copy)
    if not layers:
        return
    d = copy / ".claude"
    d.mkdir(exist_ok=True)
    local = d / "settings.local.json"
    data = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
    hooks = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    for layer in layers:
        if layer in ("skel", "skelkeep"):   # Skeleton output style; skelkeep keeps the built-in coding instructions
            sd = d / "output-styles"; sd.mkdir(exist_ok=True)
            txt = Path("/home/user/GithubMaster/loadout/kits/limit/skills/skills.skeleton/skeleton.md").read_text()
            if layer == "skelkeep":
                txt = txt.replace("keep-coding-instructions: false", "keep-coding-instructions: true")
            (sd / "Skeleton.md").write_text(txt)
            data["outputStyle"] = "Skeleton"
            continue
        if layer == "noagent":
            deny = data.setdefault("permissions", {}).setdefault("deny", [])
            deny += [t for t in ("Task", "Agent") if t not in deny]
            continue
        if layer == "slim":
            deny = data.setdefault("permissions", {}).setdefault("deny", [])
            deny += [t for t in SLIM_DENY if t not in deny]
            continue
        script = HERE / "layers" / f"{layer}.py"
        script.parent.mkdir(exist_ok=True)
        script.write_text(LAYERS[layer])
        hooks.append({"hooks": [{"type": "command", "command": f"python3 -B {script}"}]})
    local.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
