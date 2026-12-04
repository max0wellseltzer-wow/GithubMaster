"""Deny the tools a coding repo never calls, so their schemas leave every request of every session.

    python <GithubMaster>/loadout/kits/limit/deny/deny.tools/install.py <repo>
    python install.py --selftest

Every tool Claude Code offers is described in full at the start of every request, used or not. A denied
tool is not offered, so its description is never sent. Measured 2026-11-23 on this PC: a session with Max's
own user deny list started with 21,895 tokens, one without it with 43,432 (sonnet, one turn each). A copy of
GithubMaster downloaded elsewhere has none of Max's user settings, so the preset has to carry the list.

Also turns on tool search (MCP tool schemas load when a session asks for one, not at start) and caps the
skill listing at 3% of the context. Only tools a coding session in a repo does not need are denied: no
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


def selftest() -> int:
    """Installed into a throwaway git repo that has a deny rule and a skill budget of its own: every unused tool
    denied, tool search on, both of the repo's own settings kept, no reading, editing or shell tool denied, a second
    install changes nothing."""
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        settings = lambda: json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        (repo / ".claude").mkdir()
        (repo / ".claude/settings.json").write_text(json.dumps({"permissions": {"deny": ["Read(./secret.txt)"]},
                                                                "skillListingBudgetFraction": 0.1}), encoding="utf-8")
        install(repo)
        deny = settings().get("permissions", {}).get("deny", [])
        bad += [f"not denied: {sorted(set(UNUSED) - set(deny))}"] * (not set(UNUSED) <= set(deny))
        bad += ["the repo's own deny rule was lost"] * ("Read(./secret.txt)" not in deny)
        bad += ["tool search is not on"] * (settings().get("env", {}).get("ENABLE_TOOL_SEARCH") != "true")
        bad += ["the repo's own skill budget was overwritten"] * (settings().get("skillListingBudgetFraction") != 0.1)
        bad += ["a tool a coding session needs was denied"] * any(rule in deny for rule in ("Read", "Edit", "Write", "Bash", "Agent", "Task"))
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        fresh = Path(tmp) / "fresh"
        subprocess.run(["git", "init", "-q", str(fresh)], check=True)
        install(fresh)
        bad += ["a repo with no skill budget did not get 3%"] * (json.loads((fresh / ".claude/settings.json").read_text(encoding="utf-8")).get("skillListingBudgetFraction") != 0.03)
    for item in bad:
        print("  " + item)
    print("DENY.TOOLS FAILED" if bad else "DENY.TOOLS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("deny.tools installed")
