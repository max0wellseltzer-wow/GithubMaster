"""tools.lean, then further: deny every tool a coding session can do without, so only the core definitions ride along.

    python <GithubMaster>/loadout/kits/tools/tools.core/install.py <repo> [--no-agents] [--keep <Tool> ...]
    python install.py --selftest

Runs tools.lean first (its 16 rules, its config/tools-kept.txt), then denies MORE below: the app and cloud tools
(SuggestSkills, ShowOnboardingRolePicker, SearchPlugins and the like, which no repo's work calls), the agent-team
tools, the web tools, Skill, the plan and question tools, and graphify's MCP tools (fractal cards locate instead).
Kept: Bash, PowerShell, Read, Edit, Write, Glob, Grep, ToolSearch, and Task unless --no-agents.
A tool named with --keep (or already in config/tools-kept.txt) is never denied.

Denying Skill stops Claude from starting a skill itself; Max can still type one. Denying Task (--no-agents) means
no subagents: lean-long's step 3 (wide reading in a haiku subagent) is then done in the main session.

Measured 2026-11-25 (workshop/research/2026-11-25_stack-experiments), lean-long, haiku, 15 graded questions each,
all 15/15 right: the first request falls from 19,806 tokens to 11,937 (8,970 with --no-agents). With skills.skeleton
on top, list cost -44% (-55% with --no-agents) against lean-long alone. Safe to run again.
"""

import json
import sys
import tempfile
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

_spec = importlib.util.spec_from_file_location("tools_lean", HERE.parent / "tools.lean" / "install.py")
lean = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lean)

MORE = ["ListConnectors", "ListPlugins", "ListSkills", "McpTaskCheck", "SearchMcpRegistry", "SearchPlugins",
        "SearchSkills", "SendUserFile", "ShowOnboardingRolePicker", "SuggestConnectors", "SuggestPluginInstall",
        "SuggestSkills", "ReadNotifications", "ListMcpResourcesTool", "ReadMcpResourceTool", "ReadMcpResourceDirTool",
        "ListAgents", "Monitor", "SendMessage", "TaskStop", "WebSearch", "WebFetch", "Skill", "TodoWrite",
        "AskUserQuestion", "EnterPlanMode", "ExitPlanMode", "mcp__graphify"]
AGENTS = ["Task"]


def install(repo: Path, no_agents: bool = False, keep: tuple[str, ...] = ()) -> list[str]:
    repo = Path(repo).resolve()
    kept = set(lean.install(repo, keep))
    rules = [name for name in MORE + (AGENTS if no_agents else []) if name not in kept]
    settings_merge.merge(repo, deny=rules)
    return rules


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    bad += [f"{name} would be denied" for name in (lean.NEVER - {"Task", "Skill"}) & set(MORE)]
    install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a rule is missing"] * (not (set(MORE) | set(lean.OFF)) <= set(deny))
    bad += ["a rule was written twice"] * (len(deny) != len(set(deny)))
    bad += ["Task denied without --no-agents"] * ("Task" in deny)
    install(repo, no_agents=True, keep=("WebSearch",))
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["--no-agents left Task"] * ("Task" not in deny)
    bad += ["a kept tool was denied"] * ("WebSearch" in deny)
    for item in bad:
        print("  " + item)
    print("TOOLS CORE FAILED" if bad else f"TOOLS CORE OK ({len(MORE)} more tools out)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    keep = tuple(args[i + 1] for i, a in enumerate(args) if a == "--keep")
    out = install(Path(args[0]), "--no-agents" in args, keep)
    print(f"tools.core installed: {len(out)} more tools denied")
