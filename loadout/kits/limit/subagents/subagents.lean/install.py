"""subagents.lean: two helper types that start small, because a helper's start is mostly its tool list.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.lean/install.py <repo>
    python install.py --selftest

Copies lean-reader.md (Read, Grep, Glob, Bash; haiku) and lean-worker.md (+ Edit, Write; sonnet) into
<repo>/.claude/agents/. A session started after this offers them as subagent_type lean-reader / lean-worker.
Why: a helper that only replies "ok" started at 54,308 tokens as general-purpose in a cloud chat, 53,750 as
Explore, 22,057 as claude-code-guide (5 tools): the tool schemas are the start. Measured 2026-11-25, headless,
haiku, one task (count loadout/ files calling settings_merge.merge(; truth 55), 5 v 5: lean-reader 5/5 right,
median 3,515 units (1-hour cache writes 2x) against general-purpose 22,708, -85%; no run overlapped
(lean 3,492-6,003, general 22,080-30,966). Start 3,881 vs 16,394 tokens. Wide reading (14 files, sonnet lead,
both helpers on haiku), 5 v 5: 5/5 each, median 27k v 50k units, -45%, no overlap. Not measured: a task that needs a tool
the lean types lack (they cannot fetch the web or use MCP: pick general-purpose for those).
Also apex-reader.md (haiku) and apex-worker.md (sonnet): the same tool lists with x-apex's steps, the default
helpers since 2026-11-29 (Max: "use x-apex for all subagents that do not need to do specific tasks a different
workflow would be better at"). x-apex was cheapest per right answer on the 2026-11-28/29 bench as a whole preset;
as a helper it is not yet measured on its own.
Safe to run again: an agent file already there with other text is left as it is and said.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AGENTS = ("lean-reader.md", "lean-worker.md", "apex-reader.md", "apex-worker.md")


def install(repo: Path) -> list:
    dest = Path(repo).resolve() / ".claude" / "agents"
    dest.mkdir(parents=True, exist_ok=True)
    said = []
    for name in AGENTS:
        target, source = dest / name, HERE / name
        if target.is_file() and target.read_text(encoding="utf-8") != source.read_text(encoding="utf-8"):
            said.append(f"kept       {target} (it differs from this piece's; not overwritten)")
            continue
        shutil.copyfile(source, target)
        said.append(f"agent      {target}")
    return said


def selftest() -> int:
    for name in AGENTS:
        text = (HERE / name).read_text(encoding="utf-8")
        head = text.split("---")[1]
        assert f"name: {name[:-3]}" in head and "tools:" in head and "model:" in head, name
        tools = next(line for line in head.splitlines() if line.startswith("tools:"))
        assert "WebFetch" not in tools and "mcp" not in tools.lower() and "Agent" not in tools, name   # no big tools
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        assert all((repo / ".claude" / "agents" / n).is_file() for n in AGENTS)
        (repo / ".claude" / "agents" / "lean-reader.md").write_text("mine")
        said = install(repo)
        assert (repo / ".claude" / "agents" / "lean-reader.md").read_text() == "mine"   # never overwrite theirs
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
