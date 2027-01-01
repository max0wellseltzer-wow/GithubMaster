"""deck install FOLDER --save: the session settings GithubMaster measured as its cheapest whole preset (lean-bone),
carried by Deck, so a Deck session starts from that floor and Deck's own savers (rebirth, preload, res_judicata,
orient) come on top.

Each lever names where it was measured. Nothing here is Deck's own guess: the values are lean-bone's, copied from
GithubMaster loadout/presets/use/lean-bone.json, loadout/kits/limit/tools/tools.core/install.py (KNOWN, AGENTS) and
loadout/kits/limit/skills/skills.skeleton/skeleton.md at GithubMaster 5580acae. GithubMaster's own record of them:
workshop/research/2026-11-25_stack-experiments (lean-bone against lean-long: haiku recall -56%, 15 runs each, 15/15
right; sonnet edit -62%, 4 runs each, 4/4 right, re-measured 2026-11-28).

What --save leaves out of a normal `deck install`: the deck MCP server (its tool list rides every request; the `deck`
command does the same work through Bash) and the deck skill (Skill is denied, as in lean-bone).
A repo's own `config/tools-kept.txt` (one tool name per word, GithubMaster's convention) keeps those tools allowed.
"""
from __future__ import annotations

import json
import os

SOURCE = "GithubMaster 5580acae: loadout/presets/use/lean-bone.json, tools.core, skills.skeleton"

# tools.core KNOWN (every built-in tool outside its KEEP set) plus AGENTS (--no-agents), as lean-bone installs them
DENY = sorted({
    "Artifact", "ArtifactComments", "ArtifactData", "BashOutput", "CronCreate", "CronDelete", "CronList", "DesignSync",
    "EnterWorktree", "ExitWorktree", "KillShell", "LSP", "ListAgents", "ListConnectors", "ListMcpResourcesTool",
    "ListPlugins", "ListSkills", "McpTaskCheck", "McpTaskResumePolling", "McpTaskShowQuestion", "Monitor",
    "NotebookEdit", "NotebookRead", "PushNotification", "ReadMcpResourceDirTool", "ReadMcpResourceTool",
    "ReadNotifications", "RemoteTrigger", "ReportFindings", "ScheduleWakeup", "SearchMcpRegistry", "SearchPlugins",
    "SearchSkills", "SendFeedback", "SendMessage", "SendUserFile", "ShowOnboardingRolePicker", "Skill",
    "SuggestConnectors", "SuggestPluginInstall", "SuggestSkills", "TaskCreate", "TaskGet", "TaskList", "TaskUpdate",
    "WebFetch", "WebSearch", "Workflow", "Task", "Agent"})

ENV = {
    "BASH_MAX_OUTPUT_LENGTH": "12000",
    "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "8000",
    "MAX_MCP_OUTPUT_TOKENS": "8000",
    "ENABLE_TOOL_SEARCH": "true",
    "CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1",
    "CLAUDE_CODE_GOAL_CHECKIN_MINUTES": "0",
    "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION": "false",
}

SETTINGS = {
    "promptCacheTtl": "1h",
    "outputStyle": "Skeleton",
    "autoMemoryEnabled": False,
    "awaySummaryEnabled": False,
    "skillListingBudgetFraction": 0.03,
    "skillListingMaxDescChars": 250,
}

STYLE_FILE = "skeleton.md"
STYLE = """---
name: Skeleton
description: Fewest tokens. Answer only; one chained command instead of many; stop when it is known.
keep-coding-instructions: false
---
You are a coding agent in the repository at the current directory. Use the tools to find facts; never guess.
- Fewest tool calls: chain grep -rn / find / wc in one Bash command. Read line ranges, never whole big files.
- Batch independent calls into one message. Stop as soon as the answer is known; do not verify twice.
- Edits: smallest change that does the job; run the repo's own tests once.
- Reply: the answer only. No preamble, no recap. Code, commands and errors stay exact and whole.
"""

MARK = ".deck-save.json"  # in FOLDER/.claude: what --save added, so uninstall takes out exactly that


def kept(folder: str) -> set:
    p = os.path.join(folder, "config", "tools-kept.txt")
    try:
        with open(p, encoding="utf-8") as f:
            return set(f.read().split())
    except OSError:
        return set()


def apply(cfg: dict, folder: str) -> dict:
    """Merge the levers into a settings dict (in place). Returns what was added, for the marker.
    A value the folder already set to something else is kept and reported, never overwritten."""
    folder = os.path.expanduser(folder)
    added: dict = {"deny": [], "env": [], "settings": [], "kept": [], "style": ""}
    deny = cfg.setdefault("permissions", {}).setdefault("deny", [])
    keep = kept(folder)
    for t in DENY:
        if t in keep:
            added["kept"].append(t)
        elif t not in deny:
            deny.append(t)
            added["deny"].append(t)
    env = cfg.setdefault("env", {})
    for k, v in ENV.items():
        if k not in env:
            env[k] = v
            added["env"].append(k)
        elif env[k] != v:
            added["kept"].append(f"env {k}={env[k]}")
    for k, v in SETTINGS.items():
        if k not in cfg:
            cfg[k] = v
            added["settings"].append(k)
        elif cfg[k] != v:
            added["kept"].append(f"{k}={json.dumps(cfg[k])}")
    sdir = os.path.join(folder, ".claude", "output-styles")
    sp = os.path.join(sdir, STYLE_FILE)
    if os.path.isfile(sp):
        with open(sp, encoding="utf-8") as f:
            if f.read() != STYLE:
                added["kept"].append(f"{sp} (not Deck's; its own text kept)")
    else:
        os.makedirs(sdir, exist_ok=True)
        with open(sp, "w", encoding="utf-8", newline="\n") as f:
            f.write(STYLE)
        added["style"] = sp
    return added


def write_mark(folder: str, added: dict) -> None:
    p = os.path.join(os.path.expanduser(folder), ".claude", MARK)
    old = read_mark(folder)
    for k in ("deny", "env", "settings"):
        added[k] = sorted(set(old.get(k, [])) | set(added[k]))
    added["style"] = added["style"] or old.get("style", "")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(added, f, indent=2)


def read_mark(folder: str) -> dict:
    try:
        with open(os.path.join(os.path.expanduser(folder), ".claude", MARK), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def remove(cfg: dict, folder: str) -> str:
    """Take out exactly what --save added (per the marker). Returns a short note, '' when there was nothing."""
    m = read_mark(folder)
    if not m:
        return ""
    deny = cfg.get("permissions", {}).get("deny", [])
    cfg.setdefault("permissions", {})["deny"] = [t for t in deny if t not in set(m.get("deny", []))]
    if not cfg["permissions"]["deny"]:
        del cfg["permissions"]["deny"]
    if not cfg["permissions"]:
        del cfg["permissions"]
    env = cfg.get("env", {})
    for k in m.get("env", []):
        if env.get(k) == ENV.get(k):
            env.pop(k, None)
    if "env" in cfg and not cfg["env"]:
        del cfg["env"]
    for k in m.get("settings", []):
        if k in cfg and cfg[k] == SETTINGS.get(k):
            del cfg[k]
    sp = m.get("style") or ""
    if sp and os.path.isfile(sp):
        with open(sp, encoding="utf-8") as f:
            same = f.read() == STYLE
        if same:
            os.remove(sp)
            d = os.path.dirname(sp)
            if os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d)
    os.remove(os.path.join(os.path.expanduser(folder), ".claude", MARK))
    return "; save levers taken out"


def summary(added: dict) -> str:
    s = (f" (+ save: {len(added['deny'])} tools denied, {len(added['env'])} env caps, {len(added['settings'])} "
         f"settings, Skeleton style{'' if added['style'] else ' already there'}; no deck MCP server or deck skill in this folder; "
         f"from {SOURCE})")
    if added["kept"]:
        s += " kept as the folder had them: " + ", ".join(added["kept"])
    return s
