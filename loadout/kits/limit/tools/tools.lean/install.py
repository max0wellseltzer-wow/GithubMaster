"""Take out of a repo's sessions the built-in tools long coding work never calls, so their definitions stop riding
along in every request.

    python <GithubMaster>/loadout/kits/limit/tools/tools.lean/install.py <repo> [--keep <Tool> ...] [--more | --min]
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
names it with --keep: the name goes to config/tools-kept.txt, its rule is taken out, and no later run of this piece
or of a preset puts it back (GithubMaster kept Workflow until Max cut it, 2026-12-04). Merged with the repo's
own rules; safe to run again. A first argument that is a flag (`--help`) or no folder is refused: nothing is
written and the two lines above are printed (selftest).

deny.tools (kits/limit/deny) is the other tool cut, and both stay as stackables. Max, 2026-11-23: "Keep tools.lean" (for
lean-long), then "have one that still runs deny.tools" (solo-recall does). deny.tools denies 14 of these 16 and also
turns on tool search and caps the skill listing. This one only denies, and is the cut lean-long fixes.
Stacked together in either order they leave 16 rules, none twice (run 2026-11-23).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

OFF = ["NotebookEdit", "CronCreate", "CronDelete", "CronList", "ScheduleWakeup", "RemoteTrigger", "PushNotification",
       "DesignSync", "Artifact", "ArtifactComments", "ArtifactData", "Workflow", "ReportFindings", "EnterWorktree",
       "ExitWorktree", "SendFeedback"]
# --more: the app's own tools, never called in 816 long-task turns (ticket 20, 2026-11-25: Bash, Read, Edit and Grep
# were the only tools used) and newer than OFF. Not in lean-long's own line; an arm measures them first.
MORE = ["ListConnectors", "ListPlugins", "ListSkills", "McpTaskCheck", "ReadNotifications", "SearchMcpRegistry",
        "SearchPlugins", "SearchSkills", "SendUserFile", "ShowOnboardingRolePicker", "SuggestConnectors",
        "SuggestPluginInstall", "SuggestSkills"]
# --min (ticket 22): MORE and every tool but the four the long task ever called, and ToolSearch (denying it
# backfires). An experiment: it takes Grep, Glob, Task and Skill too, which NEVER keeps for everyone else.
MIN = MORE + ["Grep", "Glob", "Task", "Skill", "WebSearch", "WebFetch", "Monitor", "ListAgents", "SendMessage", "TaskStop"]
CORE = {"Bash", "Read", "Edit", "Write", "ToolSearch", "PowerShell"}
NEVER = {"ToolSearch", "Bash", "PowerShell", "Read", "Edit", "Write", "Glob", "Grep", "Task", "Skill"}


KEPT = "config/tools-kept.txt"


def install(repo: Path, keep: tuple[str, ...] = (), off: list[str] | None = None, more: bool = False,
            least: bool = False) -> list[str]:
    """Deny `off` (tools.cloudcut's own list), else OFF (plus MORE with `more`, or MIN with `least`), less the
    tools the repo keeps; a tool kept now loses the rule an earlier run gave it. One deny-with-keep code for both."""
    repo = Path(repo).resolve()
    listed = repo / KEPT
    kept = set(listed.read_text(encoding="utf-8").split()) if listed.is_file() else set()
    if set(keep) - kept:
        kept |= set(keep)
        listed.parent.mkdir(parents=True, exist_ok=True)
        listed.write_text("".join(name + "\n" for name in sorted(kept)), encoding="utf-8")
    if off is None:
        off = OFF + (MIN if least else MORE if more else [])
    settings_merge.merge(repo, deny=[name for name in off if name not in kept])
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    rules = settings.get("permissions", {}).get("deny", [])
    if kept & set(rules):
        settings["permissions"]["deny"] = [rule for rule in rules if rule not in kept]
        settings_merge.save(target, settings)
    return sorted(kept)


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    bad += [f"{name} would be denied" for name in NEVER & set(OFF)]
    install(repo)
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a tool rule is missing"] * (not set(OFF) <= set(deny))
    bad += ["a rule was written twice"] * (len(deny) != len(set(deny)))
    install(repo, keep=("Workflow",))
    install(repo)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["a kept tool is still denied, or came back on the next run"] * ("Workflow" in deny)
    bad += ["keeping one tool let another back"] * (set(OFF) - {"Workflow"} != set(deny))
    bad += [f"{name} would be denied by --more" for name in NEVER & set(MORE)]
    install(repo, more=True)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["--more did not deny the app's tools"] * (not set(MORE) <= set(deny))
    bad += [f"--min would deny {name}" for name in CORE & set(MIN)]
    install(repo, least=True)
    deny = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    bad += ["--min did not deny Grep and Task"] * (not {"Grep", "Task"} <= set(deny))
    bad += settings_merge.unmade_repo(Path(__file__))    # `install.py --help` once made ./--help/.claude/settings.json
    import subprocess
    fresh = Path(tempfile.mkdtemp())
    done = subprocess.run([sys.executable, "-B", __file__, str(fresh), "--keep", "Workflow", "--help"], capture_output=True)
    bad += ["`install.py <repo> --help` kept --help as a tool, or wrote something"] * (done.returncode != 1 or any(fresh.iterdir()))
    for flag, some in (("--more", MORE), ("--min", MIN)):           # presets call it with these two
        told = Path(tempfile.mkdtemp())
        done = subprocess.run([sys.executable, "-B", __file__, str(told), flag, "--keep", "Workflow"], capture_output=True, text=True)
        rules = json.loads((told / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"] if done.returncode == 0 else []
        bad += [f"`install.py <repo> {flag} --keep Workflow` did not deny its tools and keep only Workflow: exit {done.returncode}"] * (
            not set(some) <= set(rules) or "Workflow" in rules or (told / KEPT).read_text(encoding="utf-8").split() != ["Workflow"])
    for item in bad:
        print("  " + item)
    print("TOOLS LEAN FAILED" if bad else f"TOOLS LEAN OK ({len(OFF)} tools out)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kept = install(settings_merge.repo_arg(sys.argv[1:], __doc__, flags=("--keep", "--more", "--min")), tuple(arg for arg in sys.argv[2:] if arg not in ("--keep", "--more", "--min")),
                   more="--more" in sys.argv[2:], least="--min" in sys.argv[2:])
    print("tools.lean installed" + (f" (kept: {', '.join(kept)})" if kept else ""))
