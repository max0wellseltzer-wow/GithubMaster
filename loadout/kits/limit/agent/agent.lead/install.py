"""Run a repo's main session as a lead agent with a short tool list, so the tool definitions every request carries are only the ones it uses.

    python <GithubMaster>/loadout/kits/limit/agent/agent.lead/install.py <repo>
    python install.py --selftest

Writes .claude/agents/lead.md (tools: Read, Edit, Write, Bash, Grep, Glob, Agent, Skill, ToolSearch; a short body
carrying the workspace's preset steps when .claude/preset.md exists) and sets the top-level setting "agent": "lead"
(a top-level key), which makes the main session that agent. An allowlist does not rot: a tool a newer CLI adds
stays out until it is named here, where tools.lean and deny.tools deny by name and miss it.
Seen live 2026-11-28 (2.1.332, haiku, empty git repo, "Reply OK"): the session started with 7 tools (Read, Edit,
Write, Bash, Task, Skill, ToolSearch; this CLI has no separate Grep or Glob) and a first request of 15,842 tokens,
against 39 tools and 39,532 tokens with no agent set. One run each: a lead, not a measure.
A repo that already sets another "agent" keeps it, and is told. In no preset: a third stackable beside tools.lean
(lean-long) and deny.tools (solo-recall); replacing either is the owner's call. Safe to run again.
"""

import json
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

TOOLS = ["Read", "Edit", "Write", "Bash", "Grep", "Glob", "Agent", "Skill", "ToolSearch"]
STEPS = ["Batch independent calls in one message: every turn re-reads the whole prefix.",
         "Read by line range, never a whole big file. Hand wide reading to a subagent that returns a card.",
         "End with three lines: RESULT / FILES / OPEN."]


def text(repo: Path) -> str:
    """lead.md: the allowlist and the workspace's own steps (its preset's, else STEPS)."""
    preset = repo / ".claude" / "preset.md"
    steps = preset.read_text(encoding="utf-8").strip().splitlines() if preset.is_file() else STEPS
    return ("---\nname: lead\ndescription: The main session of this workspace, with only the tools it uses.\n"
            f"tools: {', '.join(TOOLS)}\n---\nYou lead the work in this repo.\n\n" + "\n".join(steps) + "\n")


def setting(repo: Path, values: dict) -> dict:
    """Set top-level settings keys the repo's settings do not have yet; one already there is kept."""
    target = settings_merge.repo_folder(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    for key, value in values.items():
        settings.setdefault(key, value)
    settings_merge.save(target, settings)
    return settings


def install(repo: Path) -> str:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    agents = repo / ".claude" / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    (agents / "lead.md").write_text(text(repo), encoding="utf-8", newline="\n")
    got = setting(repo, {"agent": "lead"}).get("agent")
    return "agent.lead installed" if got == "lead" else f"agent.lead: lead.md written, but this repo already runs agent {got!r}: kept"


def selftest() -> int:
    import tempfile
    bad, repo, other = [], Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    install(repo)
    said = install(repo)
    lead = (repo / ".claude" / "agents" / "lead.md").read_text(encoding="utf-8")
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["the setting agent is not lead"] * (settings.get("agent") != "lead" or said != "agent.lead installed")
    bad += ["lead.md lacks the allowlist"] * (f"tools: {', '.join(TOOLS)}" not in lead or not lead.startswith("---\nname: lead\n"))
    (other / ".claude").mkdir()
    (other / ".claude" / "settings.json").write_text('{"agent": "mine"}', encoding="utf-8")
    (other / ".claude" / "preset.md").write_text("PRESET x\n1. a step\n", encoding="utf-8")
    said = install(other)
    bad += ["an agent the repo set was replaced"] * (json.loads((other / ".claude" / "settings.json").read_text(
        encoding="utf-8")).get("agent") != "mine" or "kept" not in said)
    bad += ["the preset's steps are not in lead.md"] * ("1. a step" not in (other / ".claude" / "agents" / "lead.md").read_text(encoding="utf-8"))
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("AGENT LEAD FAILED" if bad else "AGENT LEAD OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
