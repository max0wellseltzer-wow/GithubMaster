"""Leave a repo's sessions only the core tools: every other built-in tool is denied, so its definition stops
riding along in every request.

    python <GithubMaster>/loadout/kits/limit/tools/tools.core/install.py <repo> [--no-agents] [--keep <Tool> ...]
    python install.py --selftest

tools.lean denies 16 tools by name and keeps the rest; this one denies every tool it knows except KEEP. Bench
2026-11-25 (headless, haiku/sonnet/opus, 269 short runs and 6-step sessions resumed in one conversation):

    start of a session ("say hi")       39,537 tokens all tools   ->   6,485 with Bash, Read, Edit, Write, ToolSearch
    what one kept tool adds per turn    Workflow 8.4k, Skill 8.3k, Monitor 2.9k, SendMessage 2.0k, SendUserFile 1.1k,
                                        WebSearch 0.6k, ListAgents 0.5k, WebFetch 0.4k; ToolSearch, TaskStop,
                                        TodoWrite, AskUserQuestion about 0
    6-step session, sonnet              GithubMaster's settings 528k tokens $0.80; with the rtk pytest fix 434k $0.65;
                                        and this piece without Agent 174k $0.34; with Agent kept 209k $0.47
    every arm passed every step's hidden check.

Agent (Task) is kept: Max runs many-agent work, and it costs about 20% on a 6-step session. Skill is denied
(its listing is the dearest line in the request); a repo that wants skills back runs this with --keep Skill.
--no-agents denies Agent (Task) too: no subagents (lean-bone). Measured 2026-11-25
(workshop/research/2026-11-25_stack-experiments), with skills.skeleton, against lean-long before this piece: haiku
recall -55% with --no-agents, -44% without; sonnet edit -44% and -39%, every run right.
Kept tools are the ones in config/tools-kept.txt, shared with tools.lean (GithubMaster kept Workflow until 2026-12-04), so a
tool one piece keeps the other never denies. Stacks on tools.lean, deny.tools and anything; safe to run again.
No repo, a first argument that is a flag or no folder, or a later flag that is not --no-agents or --keep is
refused: nothing is written and the two lines above are printed (selftest).
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

KEEP = {"Bash", "PowerShell", "Read", "Edit", "Write", "Glob", "Grep", "ToolSearch", "Task", "Agent", "TaskStop",
        "TodoWrite", "AskUserQuestion", "EnterPlanMode", "ExitPlanMode"}
# every built-in tool seen in a session's init list on Max's PC (tools.lean) and in a cloud session (2026-11-25)
KNOWN = sorted({
    "Artifact", "ArtifactComments", "ArtifactData", "BashOutput", "CronCreate", "CronDelete", "CronList", "DesignSync",
    "EnterWorktree", "ExitWorktree", "KillShell", "LSP", "ListAgents", "ListConnectors", "ListMcpResourcesTool",
    "ListPlugins", "ListSkills", "McpTaskCheck", "McpTaskResumePolling", "McpTaskShowQuestion", "Monitor",
    "NotebookEdit", "NotebookRead", "PushNotification", "ReadMcpResourceDirTool", "ReadMcpResourceTool",
    "ReadNotifications", "RemoteTrigger", "ReportFindings", "ScheduleWakeup", "SearchMcpRegistry", "SearchPlugins",
    "SearchSkills", "SendFeedback", "SendMessage", "SendUserFile", "ShowOnboardingRolePicker", "Skill",
    "SuggestConnectors", "SuggestPluginInstall", "SuggestSkills", "TaskCreate", "TaskGet", "TaskList", "TaskUpdate",
    "WebFetch", "WebSearch", "Workflow"} - KEEP)
LEAN = settings_merge.piece(settings_merge.find_piece("tools.lean") / "install.py")


AGENTS = ["Task", "Agent"]


def install(repo: Path, keep: tuple[str, ...] = (), no_agents: bool = False) -> list[str]:
    """tools.lean's install with KNOWN as its list: the kept-tools file and its rules live in one place."""
    return LEAN.install(repo, keep, off=KNOWN + (AGENTS if no_agents else []))


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    lean = LEAN
    bad += [f"{name} is both kept and denied" for name in KEEP & set(KNOWN)]
    bad += [f"tools.lean never denies {name}, this piece does" for name in lean.NEVER - {"Skill"} if name in KNOWN]
    bad += [f"tools.lean denies {name}, this piece leaves it" for name in lean.OFF if name not in KNOWN]
    install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a tool rule is missing"] * (not set(KNOWN) <= set(deny))
    bad += ["a rule was written twice"] * (len(deny) != len(set(deny)))
    install(repo, keep=("Skill",))
    lean.install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a kept tool is still denied, or came back on the next run"] * ("Skill" in deny)
    bad += ["keeping one tool let another back"] * (set(KNOWN) - {"Skill"} != set(deny))
    install(repo, no_agents=True)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["--no-agents left Task or Agent"] * (not set(AGENTS) <= set(deny))
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("TOOLS CORE FAILED" if bad else f"TOOLS CORE OK ({len(KNOWN)} tools out, {len(KEEP)} kept)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    repo = settings_merge.repo_arg(args, __doc__, flags=("--keep", "--no-agents"))
    keep = tuple(a for a in args[args.index("--keep") + 1:] if a != "--no-agents") if "--keep" in args else ()
    print("tools.core installed; kept beyond the core:",
          ", ".join(install(repo, keep, "--no-agents" in args)) or "none")
