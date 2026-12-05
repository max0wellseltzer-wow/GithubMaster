"""subagents.lean: two helper types that start small, because a helper's start is mostly its tool list.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.lean/install.py <repo>
    python <GithubMaster>/loadout/kits/limit/subagents/subagents.lean/install.py <repo> --with-lean   # also lean-reader/-worker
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
Since 2026-12-04 the default is four helpers: apex-reader.md (haiku), apex-worker.md (sonnet), apex-hand.md (haiku,
mechanical edits only) and apex-critic.md (sonnet, read-only second reader). Each description costs ~80 tokens in every
request; apex-hand/apex-critic are not yet benched on their own. Between 2026-11-29 and then only the first two were installed, unless --with-lean is given:
the lean pair did the same jobs and their descriptions cost ~80 tokens in every request. The bench arms that name
lean-reader in their steps pass --with-lean. apex-reader.md and apex-worker.md: the same tool lists with x-apex's steps, the default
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
APEX = ("apex-reader.md", "apex-worker.md", "apex-hand.md", "apex-critic.md")
LEAN = ("lean-reader.md", "lean-worker.md")
AGENTS = APEX + LEAN


def install(repo: Path, with_lean: bool = False) -> list:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    dest = Path(repo).resolve() / ".claude" / "agents"
    dest.mkdir(parents=True, exist_ok=True)
    said = []
    for name in APEX + (LEAN if with_lean else ()):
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
        assert all((repo / ".claude" / "agents" / n).is_file() for n in APEX)
        assert not any((repo / ".claude" / "agents" / n).exists() for n in LEAN)     # lean pair only on --with-lean
        install(repo, with_lean=True)
        assert all((repo / ".claude" / "agents" / n).is_file() for n in AGENTS)
        (repo / ".claude" / "agents" / "lean-reader.md").write_text("mine")
        said = install(repo, with_lean=True)
        assert (repo / ".claude" / "agents" / "lean-reader.md").read_text() == "mine"   # never overwrite theirs
        assert any(line.startswith("kept") for line in said)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if not a or a[0].startswith("--") or set(a[1:]) - {"--with-lean"}:
        sys.exit(__doc__)
    for line in install(Path(a[0]), with_lean="--with-lean" in a[1:]):
        print(line)
