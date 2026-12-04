"""Deny the tools a coding repo never calls, so their schemas leave every request of every session.

    python <GithubMaster>/loadout/kits/limit/deny/deny.tools/install.py <repo>
    python install.py --selftest

Every tool Claude Code offers is described in full at the start of every request, used or not. A denied
tool is not offered, so its description is never sent. Measured 2026-11-23 on this PC: a session with Max's
own user deny list started with 21,895 tokens, one without it with 43,432 (sonnet, one turn each). A copy of
GithubMaster downloaded elsewhere has none of Max's user settings, so the preset has to carry the list.

Also turns on tool search (MCP tool schemas load when a session asks for one, not at start) and sets the
skill listing's share of the context to 0.03: three times the CLI's default 0.01, so it gives the listing more
room, not less (the value is Max's own, kept). Only tools a coding session in a repo does not need are denied: no
reading, editing, shell or subagent tool is touched. A repo that needs one back deletes its line.
Stacks on anything; merged with any deny rules already there. Safe to run again. A first argument that is a
flag (`--help`) or no folder is refused: nothing is written and the two lines above are printed (selftest).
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


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    target = repo / ".claude" / "settings.json"
    settings_merge.merge(repo, deny=["Read(**/.venv/**)", "Workflow"])
    install(repo)
    install(repo)
    now = json.loads(target.read_text(encoding="utf-8"))
    deny = now.get("permissions", {}).get("deny", [])
    bad += [f"{name} is denied {deny.count(name)} times, not once" for name in UNUSED if deny.count(name) != 1]
    bad += ["the repo's own deny rule was lost"] * ("Read(**/.venv/**)" not in deny)
    bad += ["tool search is not on"] * (now.get("env", {}).get("ENABLE_TOOL_SEARCH") != "true")
    bad += [f"{key} is {now.get(key)}, not {value}" for key, value in LEAN.items() if now.get(key) != value]
    own = Path(tempfile.mkdtemp())
    settings_merge.save(own / ".claude" / "settings.json", {"skillListingBudgetFraction": 0.01})
    install(own)
    kept = json.loads((own / ".claude" / "settings.json").read_text(encoding="utf-8")).get("skillListingBudgetFraction")
    bad += [f"a repo's own skill listing cap of 0.01 became {kept}"] * (kept != 0.01)
    bad += settings_merge.unmade_repo(Path(__file__))    # `install.py --help` once made ./--help/.claude/settings.json
    for item in bad:
        print("  " + item)
    print("DENY TOOLS FAILED" if bad else f"DENY TOOLS OK ({len(UNUSED)} tools out, tool search on)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.tools installed")
