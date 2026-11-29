"""subagents.apex: one helper type, apex-worker, that works in x-apex's four turns. For rare use only.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.apex/install.py <repo>
    python install.py --selftest

Copies apex-worker.md (Read, Grep, Bash, Edit, Write; haiku) into <repo>/.claude/agents/. A session started after
this offers it as subagent_type apex-worker. Its steps are the x-apex preset's (loadout/presets/experiments/x/
x-apex.json): every grep in turn 1, every read in turn 2, every edit in turn 3, the test once in turn 4.
Why a helper and not a lead: x-apex as a lead, haiku, headroom exam: 30/30 checks at $0.014 a run against
lean-long's 42/48 at $0.026 (workshop/bench/usage.txt). It lost where a session must ask the person or resume
earlier work (wide-resume, sonnet: 2/10 right against lean-long's 10/24), and it denies Agent and
AskUserQuestion. A helper does neither, so the helper is where its steps fit (Max, 2026-11-29: "on very rare
occasions for subagents"). Not measured as a helper yet.
Safe to run again: an agent file already there with other text is left as it is and said.
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AGENTS = ("apex-worker.md",)


def install(repo: Path) -> list:
    """subagents.lean's copier (its file is not changed), loaded fresh and pointed at this piece's agent file."""
    spec = importlib.util.spec_from_file_location("subagents_lean_for_apex", HERE.parent / "subagents.lean" / "install.py")
    lean = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lean)
    lean.AGENTS, lean.HERE = AGENTS, HERE
    return lean.install(repo)


def selftest() -> int:
    for name in AGENTS:
        head = (HERE / name).read_text(encoding="utf-8").split("---")[1]
        assert f"name: {name[:-3]}" in head and "tools:" in head and "model:" in head, name
        assert "RARE USE ONLY" in head, name                                   # the lead must pick it rarely
        tools = next(line for line in head.splitlines() if line.startswith("tools:"))
        assert "WebFetch" not in tools and "mcp" not in tools.lower() and "Agent" not in tools, name
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        assert all((repo / ".claude" / "agents" / n).is_file() for n in AGENTS)
        (repo / ".claude" / "agents" / "apex-worker.md").write_text("mine")
        said = install(repo)
        assert (repo / ".claude" / "agents" / "apex-worker.md").read_text() == "mine"   # never overwrite theirs
        assert any(line.startswith("kept") for line in said)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if not a or a[0].startswith("--"):
        sys.exit(__doc__)
    for line in install(Path(a[0])):
        print(line)
