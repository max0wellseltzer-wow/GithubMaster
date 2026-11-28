"""Deny the tools a coding repo never calls, so their schemas leave every request of every session.

    python <GithubMaster>/loadout/kits/limit/deny/deny.tools/install.py <repo>

Every tool Claude Code offers is described in full at the start of every request, used or not. A denied
tool is not offered, so its description is never sent. Measured 2026-11-23 on this PC: a session with Max's
own user deny list started with 21,895 tokens, one without it with 43,432 (sonnet, one turn each). A copy of
GithubMaster downloaded elsewhere has none of Max's user settings, so the preset has to carry the list.

Also turns on tool search (MCP tool schemas load when a session asks for one, not at start) and sets the
skill listing's share of the context to 0.03: three times the CLI's default 0.01, so it gives the listing more
room, not less (the value is Max's own, kept). Only tools a coding session in a repo does not need are denied: no
reading, editing, shell or subagent tool is touched. A repo that needs one back deletes its line.
Stacks on anything; merged with any deny rules already there. Safe to run again.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

# Max's own user deny list, 2026-11-23, without his Autotrade read rules and without the subagent types.
UNUSED = ["Workflow", "Artifact", "DesignSync", "NotebookEdit", "CronCreate", "CronDelete", "CronList",
          "ScheduleWakeup", "RemoteTrigger", "PushNotification", "SendFeedback", "ReportFindings",
          "EnterWorktree", "ExitWorktree"]
LEAN = {"skillListingBudgetFraction": 0.03}


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.merge(repo, deny=UNUSED)
    settings_merge.env(repo, {"ENABLE_TOOL_SEARCH": "true"})
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    for key, value in LEAN.items():
        settings.setdefault(key, value)
    settings_merge.save(target, settings)


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("deny.tools installed")
