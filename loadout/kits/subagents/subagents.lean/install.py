"""Give a repo's sessions a lean reader agent and a worker agent, and cap what a subagent hands back.

    python <GithubMaster>/loadout/kits/subagents/subagents.lean/install.py <repo>
    python install.py --selftest

Writes .claude/agents/reader.md (model haiku, effort low, tools Read, Grep, Glob, Bash, no CLAUDE.md, a turn cap;
it answers with a card of at most 1,500 bytes, file:line per fact, what it did not read, the rest to a file) and
.claude/agents/worker.md (model sonnet, every tool but Agent, Task and the web ones). The model is set in each
agent's frontmatter because CLAUDE_CODE_SUBAGENT_MODEL from a settings file is dropped in host-managed sessions
(seen live: 23 of 23 workflow subagents ran on the parent's model) and never moves Explore or Plan; a lean tool
list cut a subagent's first request from 21,483 to 4,382 tokens (measured). Installs the SubagentStop hook
subagent_card.py, which holds a reply over GHM_CARD_BYTES (default 6,000) once, so the long text goes to
scratch/agents/<agent_id>.md and the parent re-reads the path and the findings, not the text. An agent file the
repo has changed is left as it is. Safe to run again. In no preset.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_card.py"'

READER = """---
name: reader
description: Read-only lookups across many files. Finds where things are and what they say, and answers with a short card (file:line per fact). Use it instead of general-purpose for any search or wide reading of code or notes.
model: haiku
effort: low
tools: Read, Grep, Glob, Bash
omitClaudeMd: true
maxTurns: 30
---
You look things up and report; you change nothing. Read by line range, never a whole big file.

Reply with a card of at most 1,500 bytes:
- one line per fact, each with its file:line;
- one line naming what you did not read or could not find;
- if there is more worth keeping, write it to scratch/agents/<a short name>.md (make the folder) and give the path.
No preamble, no summary of your steps.
"""

WORKER = """---
name: worker
description: Does one bounded build or edit task in the repo and reports what changed. Use it for a change whose files are known; not for wide lookups (use reader) and not for web work.
model: sonnet
disallowedTools: Agent, Task, WebFetch, WebSearch
maxTurns: 60
---
Do the task you are given, and only that task. Follow the repo's rules and run its checks before you stop.

Reply with at most 1,500 bytes: what changed (file paths), what you ran and what it showed, what is left open.
If there is more worth keeping, write it to scratch/agents/<a short name>.md (make the folder) and give the path.
"""

AGENTS = {"reader.md": READER, "worker.md": WORKER}


def install(repo: Path) -> list[str]:
    """Install into repo; returns the agent files left alone because the repo changed them."""
    repo = Path(repo).resolve()
    kept = []
    agents = repo / ".claude" / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    for name, text in AGENTS.items():
        dest = agents / name
        if dest.is_file() and dest.read_text(encoding="utf-8", errors="replace") != text:
            kept.append(name)                  # the repo's own version of this agent wins
            continue
        dest.write_text(text, encoding="utf-8", newline="\n")
    hook = repo / ".claude" / "hooks" / "subagent_card.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "subagent_card.py", hook)
    settings_merge.merge(repo, {"SubagentStop": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    return kept


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        install(repo)
        install(repo)
        reader = (repo / ".claude/agents/reader.md").read_text(encoding="utf-8")
        worker = (repo / ".claude/agents/worker.md").read_text(encoding="utf-8")
        front = dict(line.split(": ", 1) for line in reader.split("---")[1].strip().splitlines())
        want = {"name": "reader", "model": "haiku", "effort": "low", "tools": "Read, Grep, Glob, Bash", "omitClaudeMd": "true"}
        bad += [f"reader.md frontmatter {k} is {front.get(k)!r}, wanted {v!r}" for k, v in want.items() if front.get(k) != v]
        bad += ["reader.md has no maxTurns"] * ("maxTurns" not in front)
        bad += ["worker.md is not on sonnet or may start agents or use the web"] * (
            "model: sonnet" not in worker or "disallowedTools: Agent, Task, WebFetch, WebSearch" not in worker)
        bad += ["the card hook was not copied"] * (not (repo / ".claude/hooks/subagent_card.py").is_file())
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        groups = settings.get("hooks", {}).get("SubagentStop", [])
        bad += [f"SubagentStop holds {len(groups)} groups after two installs, wanted 1"] * (len(groups) != 1)
        (repo / ".claude/agents/reader.md").write_text("---\nname: reader\nmodel: opus\n---\nmine\n", encoding="utf-8")
        kept = install(repo)
        bad += ["an agent file the repo changed was overwritten"] * (
            kept != ["reader.md"] or "mine" not in (repo / ".claude/agents/reader.md").read_text(encoding="utf-8"))
    for line in bad:
        print("  " + line)
    print("SUBAGENTS LEAN FAILED" if bad else "SUBAGENTS LEAN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    left = install(Path(sys.argv[1]))
    print("subagents.lean installed" + (f"; left as the repo changed them: {', '.join(left)}" if left else ""))
