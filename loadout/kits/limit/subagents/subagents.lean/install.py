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
Since 2026-11-29 it installs only apex-reader.md (haiku) and apex-worker.md (sonnet) unless --with-lean is given:
the lean pair did the same jobs and their descriptions cost ~80 tokens in every request. The bench arms that name
lean-reader in their steps pass --with-lean. apex-reader.md and apex-worker.md: the same tool lists with x-apex's steps, the default
helpers since 2026-11-29 (Max: "use x-apex for all subagents that do not need to do specific tasks a different
workflow would be better at"). x-apex was cheapest per right answer on the 2026-11-28/29 bench as a whole preset;
apex-reader as a helper on its own, 2026-12-31 (haiku lead, one helper a run, 5 runs an arm, against general-purpose
on haiku; sheet workshop/vaults/wayfinder/first-whole-preset/helper-exam.toml): find where a thing is defined 5/5
against 5/5; count the files that call settings_merge.merge( (truth 99) 3/5 against 1/5, so a count is not safe from
either; the whole session, lead included, cost 0.71x.
VERIFIED (Max, 2026-12-26: the cheapest preset "is what we will use on haiku bots we summon to do tasks verified to be
possible to be done by them"): the two descriptions send Haiku only the kinds of task it was never WRONG on under x-apex,
on the current sheet, in 5 runs or more; `python -B loadout/skills/bench/model-router/model_route.py --verified` prints
them from the bench's rows (--selftest here fails when a kind named below is no longer verified). Read 2026-12-26: a
change to one named file with a test: hard2 48/48 ($0.005 a run; sonnet $0.049), but headroom 72/78 once the rows of
2026-12-15 were added (one session of six steps failed its last one), so headroom is off the list below. Also on it:
find where a thing is defined or held 20/20, count callers 5/5; four files changed at once 9/13, so not Haiku. x-apex has
the worst memory of the ranked presets, so the brief carries every fact. The runs were whole sessions under the preset;
apex-reader has its effort (low), tool habits and steps, not its hooks. A description guides the lead; it blocks nothing.
Safe to run again: an agent file still as an older version of this piece wrote it is brought up to date; one with any
other text is left as it is and said.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
APEX = ("apex-reader.md", "apex-worker.md")
LEAN = ("lean-reader.md", "lean-worker.md")
AGENTS = APEX + LEAN
PAST = {"02e27eb1f2a9", "d37e5b4911eb"}       # what this piece wrote before 2026-12-26: replaced, as nobody edited it
HAIKU = ("hard2", "where-forms", "where-replay", "where-find-piece", "where-rule-names", "calls-merge")


def past(path: Path) -> bool:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()[:12] in PAST


def install(repo: Path, with_lean: bool = False) -> list:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    dest = Path(repo).resolve() / ".claude" / "agents"
    dest.mkdir(parents=True, exist_ok=True)
    said = []
    for name in APEX + (LEAN if with_lean else ()):
        target, source = dest / name, HERE / name
        if target.is_file() and target.read_text(encoding="utf-8") != source.read_text(encoding="utf-8") \
                and not past(target):
            said.append(f"kept       {target} (it differs from this piece's; not overwritten)")
            continue
        shutil.copyfile(source, target)
        said.append(f"agent      {target}")
    return said


def unverified() -> list:
    """The kinds in HAIKU the bench's rows no longer show Haiku always right on. Empty where the bench is not here."""
    route = next(p for p in HERE.parents if p.name == "loadout") / "skills" / "bench" / "model-router" / "model_route.py"
    if not (route.is_file() and (route.parents[4] / "workshop" / "bench" / "armsGHM.py").is_file()):
        return []
    sys.path.insert(0, str(route.parent))
    import model_route
    now = model_route.verified(model_route.armsGHM.load())
    return [q for q in HAIKU if now.get(q, ("NO ROWS",))[0] != "VERIFIED"]


def selftest() -> int:
    assert not unverified(), f"Haiku is sent kinds the bench does not show it always right on: {unverified()}"
    for name in AGENTS:
        text = (HERE / name).read_text(encoding="utf-8")
        head = text.split("---")[1]
        assert f"name: {name[:-3]}" in head and "tools:" in head and "model:" in head, name
        tools = next(line for line in head.splitlines() if line.startswith("tools:"))
        said = next(line for line in head.splitlines() if line.startswith("description:"))
        assert ": " not in said[len("description: "):], f"{name}: a colon and a space in a plain YAML value breaks the file"
        assert "WebFetch" not in tools and "mcp" not in tools.lower() and "Agent" not in tools, name   # no big tools
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        reader = repo / ".claude" / "agents" / "apex-reader.md"
        reader.write_text("as an older version wrote it", encoding="utf-8")
        PAST.add(hashlib.sha256(reader.read_bytes()).hexdigest()[:12])
        install(repo)
        assert reader.read_text(encoding="utf-8") == (HERE / reader.name).read_text(encoding="utf-8")   # brought up to date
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
