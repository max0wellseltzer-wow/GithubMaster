"""Take out of a repo's sessions the built-in tools long coding work never calls, so their definitions stop riding
along in every request.

    python <GithubMaster>/loadout/kits/tools/tools.lean/install.py <repo>
    python install.py --selftest

A deny rule with a bare tool name removes that tool from the session's context, definition and all. Every
definition is part of the prefix each turn reads again from the cache (arXiv 2607.12161: the harness's own prefix
was 74.7% of billed cost). Probed 2026-11-23, a session started from the desktop app, haiku, no hooks, no MCP:
30 tools and 32,998 tokens at start; with this piece 15 tools and 16,027 (twice the same). Max's own user settings
already deny most of these, so his sessions gain little; this carries the cut to any repo, user and PC (and to the
bench, whose arms leave user settings out: there a GithubMaster session starts with 82 tools and 44,416 tokens).
ToolSearch is never denied: without it every deferred tool's schema is loaded whole (the same probe with ToolSearch
denied started at 58,533). Kept: Bash, PowerShell, Read, Edit, Write, Glob, Grep, Task, Skill, ToolSearch, TaskStop,
SendMessage, ListAgents, and WebSearch, WebFetch and Monitor where the session has them. A repo that wants one back
removes its rule. Merged with the repo's own rules; safe to run again.

deny.tools (kits/deny) is the other tool cut, and both stay as stackables. Max, 2026-11-23: "Keep tools.lean" (for
lean-long), then "have one that still runs deny.tools" (solo-recall does). deny.tools denies 14 of these 16 and also
turns on tool search and caps the skill listing. This one only denies, and is the cut lean-long fixes.
Stacked together in either order they leave 16 rules, none twice (run 2026-11-23).
"""

import json
import sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

OFF = ["NotebookEdit", "CronCreate", "CronDelete", "CronList", "ScheduleWakeup", "RemoteTrigger", "PushNotification",
       "DesignSync", "Artifact", "ArtifactComments", "ArtifactData", "Workflow", "ReportFindings", "EnterWorktree",
       "ExitWorktree", "SendFeedback"]
NEVER = {"ToolSearch", "Bash", "PowerShell", "Read", "Edit", "Write", "Glob", "Grep", "Task", "Skill"}


def install(repo: Path) -> None:
    settings_merge.merge(Path(repo).resolve(), deny=OFF)


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    bad += [f"{name} would be denied" for name in NEVER & set(OFF)]
    install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a tool rule is missing"] * (not set(OFF) <= set(deny))
    bad += ["a rule was written twice"] * (len(deny) != len(set(deny)))
    for item in bad:
        print("  " + item)
    print("TOOLS LEAN FAILED" if bad else f"TOOLS LEAN OK ({len(OFF)} tools out)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("tools.lean installed")
