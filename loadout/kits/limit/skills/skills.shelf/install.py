"""Take the skills this repo's own sessions are listed and never use out of the listing, and keep each one a /name
away: skillOverrides "user-invocable-only", the list coming from the repo's transcripts.

    python <GithubMaster>/loadout/kits/limit/skills/skills.shelf/install.py <repo> [--plan] [--local]
    python install.py <repo> --bytes         what the repo's own skills cost in the listing: listed vs shelved bytes
    python install.py --selftest

Listed: the names in every `skill_listing` attachment of the repo's last WINDOW sessions (~/.claude/projects/<repo as
Claude Code names it>, its worktrees and subagents too). Used: every Skill tool call's `skill`, and every `/name` the
owner typed (a <command-name> tag). Kept: used, or named in the repo's CLAUDE.md, README.md or .claude/*.md (a skill a
rule file sends sessions to). Shelved: listed, never used, not kept. Each shelved skill gets
`"skillOverrides": {"<name>": "user-invocable-only"}` merged into <repo>/.claude/settings.json (--local:
settings.local.json, which git never sees: for a repo whose own settings must not change): Claude Code then leaves
it out of the listing every request carries, and the owner can still start it with /<name>. An entry already in
skillOverrides is never changed (the owner's choice, or "off"). --plan prints the list and writes nothing. No
transcript of <repo>: nothing is shelved or written.
Born: Max's skill `skill-shelf` (brain/skill-library/skill-shelf, his PC only), mined in ticket 22 (22-mine.md).
nearest: tools.unused (deny tools never called); skills.cap (keeps skills small). delta: this one takes skills out of
the listing, which neither does, and no GithubMaster piece set skillOverrides before (levers.tsv missed the setting).
Seen on real data, 2026-11-25 (one run an arm, so about 2 digits): a headless haiku start listed 42 skills, 39,298
input tokens; all 42 "user-invocable-only" by --settings: none listed, 38,168 (-1,130, 2.9%). The same in a project's
own .claude/settings.json (what this piece writes), one turn each: 39,300 -> 38,151 (-1,149), and the model said it
saw no skill listing. Public reports say plugin skills ignore skillOverrides; in this version (Linux, cloud) the 25
plugin skills (anthropic-skills:*) left the listing too. Over a long session the cut is per request, read from cache. This cloud chat's
listing is 21,577 chars for the same 42 (chars, not billed tokens: not measured as tokens). The one transcript of
this repo used no skill, so --plan shelves all 42 (17 built in, 25 of the claude.ai plugin).
Not known: whether a cloud session honours the repo's skillOverrides for skills the platform adds; and refusals:
a session that needed a shelved skill sees only /name. Kill test: a Skill call that fails on a shelved name.
--bytes (IDEAS.md #4, 2026-12-18): measures, with no transcript needed, the listing bytes of the repo's own skills
(.claude/skills/*/SKILL.md: name plus description, the text every request carries) split into listed and shelved by
the skillOverrides in .claude/settings.json and settings.local.json: the before/after of a shelf in bytes.
Safe to run again.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G)]
import settings_merge  # noqa: E402

WINDOW = 20
HIDE = "user-invocable-only"


def sessions(repo: Path, projects: Path) -> list[list[Path]]:
    """The newest 20 sessions of `repo` with their subagents: tools.unused's own reader, called, not copied."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("tools_unused", settings_merge.find_piece("tools.unused") / "install.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.sessions(repo, projects)


def read(paths: list[Path]) -> tuple[set, set]:
    """(listed, used) across these transcripts. A line cut short or not an object is skipped."""
    listed, used = set(), set()
    for path in paths:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"skill_listing"' not in line and '"Skill"' not in line and "command-name" not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            got = row.get("attachment")
            if isinstance(got, dict) and got.get("type") == "skill_listing":
                listed |= set(got.get("names") or [])
            content = (row.get("message") or {}).get("content") or []
            for part in content if isinstance(content, list) else [content]:
                if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Skill":
                    used.add(str((part.get("input") or {}).get("skill") or "").lstrip("/"))
                text = part.get("text") if isinstance(part, dict) else part
                if isinstance(text, str):
                    used |= set(re.findall(r"<command-name>/?([^<\s]+)</command-name>", text))
    return listed, used - {""}


def named(repo: Path, names: set) -> set:
    """The listed names a rule file of the repo sends sessions to: as /name, `name`, or "name skill" (a bare word such
    as "run" or "loop" is ordinary text, not a skill named)."""
    files = [repo / "CLAUDE.md", repo / "README.md", *sorted((repo / ".claude").glob("*.md"))]
    text = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files if f.is_file())
    return {n for n in names if re.search(r"(?:/|`)" + re.escape(n) + r"(?![\w-])|(?<![\w-])" + re.escape(n) + r"`?\s+skill", text)}


def plan(repo: Path, projects: Path, file: str = "settings.json") -> dict:
    window = sessions(repo, projects)
    if not window:
        return {"sessions": 0, "shelve": [], "kept": [], "listed": 0}
    listed, used = read([f for files in window for f in files])
    have = {}
    for name in {"settings.json", file}:
        target = repo / ".claude" / name
        have |= (json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}).get("skillOverrides") or {}
    kept = {n for n in listed if n in used or n.split(":")[-1] in used} | named(repo, listed)
    return {"sessions": len(window), "listed": len(listed), "kept": sorted(kept),
            "shelve": sorted(n for n in listed - kept if n not in have)}


def install(repo: Path, projects: Path = Path.home() / ".claude" / "projects", write: bool = True,
            file: str = "settings.json") -> dict:
    repo = Path(repo).resolve()
    got = plan(repo, projects, file)
    if write and got["shelve"]:
        target = repo / ".claude" / file
        settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
        if not isinstance(settings.get("skillOverrides", {}), dict):
            raise SystemExit(f'REFUSED: "skillOverrides" in .claude/{file} is not an object. Nothing was written.')
        over = settings.setdefault("skillOverrides", {})
        for name in got["shelve"]:
            over.setdefault(name, HIDE)
        target.parent.mkdir(parents=True, exist_ok=True)
        settings_merge.save(target, settings)
    return got


def listing_bytes(repo: Path) -> dict:
    """{"listed": [n, bytes], "shelved": [n, bytes]} for the repo's own skills: name + description, as listed."""
    over = {}
    for name in ("settings.json", "settings.local.json"):
        target = Path(repo) / ".claude" / name
        try:
            over |= (json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}).get("skillOverrides") or {}
        except ValueError:
            pass
    got = {"listed": [0, 0], "shelved": [0, 0]}
    for skill in sorted((Path(repo) / ".claude" / "skills").glob("*/SKILL.md")):
        text = skill.read_text(encoding="utf-8", errors="replace")
        desc = re.search(r"^description:\s*(.*)$", text, re.M)
        size = len(skill.parent.name.encode()) + len((desc.group(1) if desc else "").encode()) + 4   # "- name: desc\n"
        side = got["shelved" if over.get(skill.parent.name) in (HIDE, "off") else "listed"]
        side[0], side[1] = side[0] + 1, side[1] + size
    return got


def selftest() -> int:
    import tempfile
    bad, home = [], Path(tempfile.mkdtemp())
    repo = home / "my repo"
    repo.mkdir()
    folder = home / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
    (folder / "s1" / "subagents").mkdir(parents=True)
    listing = json.dumps({"type": "attachment", "attachment": {"type": "skill_listing", "names": [
        "pdf", "docx", "loop", "anthropic-skills:xlsx", "anthropic-skills:sutra", "dataviz", "keep-me", "run"]}})
    skill = lambda n: json.dumps({"message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": n}}]}})  # noqa: E731
    typed = json.dumps({"message": {"role": "user", "content": "<command-name>/loop</command-name> 5m"}})
    (folder / "s1.jsonl").write_text("\n".join([listing, skill("pdf"), typed, listing[:-7]]), encoding="utf-8")
    (folder / "s1" / "subagents" / "agent-a.jsonl").write_text(skill("anthropic-skills:sutra"), encoding="utf-8")
    (repo / "CLAUDE.md").write_text("Use the keep-me skill for releases, and run the tests first.\n", encoding="utf-8")
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(json.dumps({"skillOverrides": {"dataviz": "off"}, "env": {"A": "1"}}), encoding="utf-8")
    (home / "other").mkdir()
    bad += ["a repo with no transcript was given overrides"] * bool(install(home / "other", home / "projects")["shelve"] or (home / "other" / ".claude").exists())
    got = install(repo, home / "projects")
    s = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    over = s.get("skillOverrides", {})
    bad += [f"shelved {got['shelve']}, not anthropic-skills:xlsx, docx and run"] * (got["shelve"] != ["anthropic-skills:xlsx", "docx", "run"])
    bad += ["a skill the Skill tool started was shelved"] * ("pdf" in over)
    bad += ["a skill the owner typed as /name was shelved"] * ("loop" in over)
    bad += ["a skill a subagent started was shelved"] * ("anthropic-skills:sutra" in over)
    bad += ["a skill CLAUDE.md names was shelved"] * ("keep-me" in over)
    bad += ["the owner's own override was changed"] * (over.get("dataviz") != "off")
    bad += ["another setting was lost"] * (s.get("env") != {"A": "1"})
    bad += ["a shelved skill is not user-invocable-only"] * (over.get("docx") != HIDE)
    again = install(repo, home / "projects", write=False)
    bad += ["a second run would shelve again"] * bool(again["shelve"])
    again = install(repo, home / "projects", write=False, file="settings.local.json")
    bad += ["--local would shelve again what settings.json already shelves"] * bool(again["shelve"])
    (repo / ".claude" / "settings.json").write_text(json.dumps({"env": {"A": "1"}}), encoding="utf-8")
    local = install(repo, home / "projects", file="settings.local.json")
    wrote = json.loads((repo / ".claude" / "settings.local.json").read_text(encoding="utf-8")).get("skillOverrides", {})
    bad += ["--local did not write settings.local.json"] * (sorted(wrote) != local["shelve"] or not wrote)
    bad += ["--local wrote settings.json"] * ("skillOverrides" in json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")))
    for n, desc in (("aa", "x" * 96), ("bb", "y" * 46)):
        (repo / ".claude" / "skills" / n).mkdir(parents=True)
        (repo / ".claude" / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {desc}\n---\n", encoding="utf-8")
    (repo / ".claude" / "settings.local.json").write_text(json.dumps({"skillOverrides": {"bb": HIDE}}), encoding="utf-8")
    measured = listing_bytes(repo)
    bad += [f"--bytes measured {measured}, not 1 listed of 102 B and 1 shelved of 52 B"] * (measured != {"listed": [1, 102], "shelved": [1, 52]})
    for item in bad:
        print("  " + item)
    print("SKILLS SHELF FAILED" if bad else f"SKILLS SHELF OK (shelved {', '.join(got['shelve'])}; kept {', '.join(got['kept'])})")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--plan", action="store_true", help="print the list; write nothing")
    ap.add_argument("--local", action="store_true", help="write .claude/settings.local.json, not settings.json")
    ap.add_argument("--bytes", action="store_true", help="listing bytes of the repo's own skills: listed vs shelved")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    if a.bytes:
        m = listing_bytes(a.repo)
        total = m["listed"][1] + m["shelved"][1]
        print(f"skills.shelf --bytes: {m['listed'][0] + m['shelved'][0]} skills, {total:,} B if all listed; "
              f"{m['listed'][0]} listed {m['listed'][1]:,} B; {m['shelved'][0]} shelved {m['shelved'][1]:,} B saved per request")
        sys.exit(0)
    done = install(a.repo, write=not a.plan, file="settings.local.json" if a.local else "settings.json")
    print(f"skills.shelf: {done['sessions']} sessions read, {done['listed']} skills listed; "
          f"{'would shelve' if a.plan else 'shelved'} {len(done['shelve'])}: {', '.join(done['shelve']) or 'none'}; "
          f"kept {', '.join(done['kept']) or 'none'}")
