"""skillsGHM - the skill catalogue of GithubMaster: list it, check it, and install chosen skills into a repo.

    python <GithubMaster>/loadout/skillsGHM.py list [--theme <theme>]          every skill: theme, name, one line
    python <GithubMaster>/loadout/skillsGHM.py check                           every SKILL.md valid; exit 1 names each fault
    python <GithubMaster>/loadout/skillsGHM.py overlap [--max N]               skills of different ideas that run the same command
    python <GithubMaster>/loadout/skillsGHM.py install <repo> <name|theme> ...  copy skills to <repo>/.claude/skills/
    python <GithubMaster>/loadout/skillsGHM.py install <repo> --all
    python <GithubMaster>/loadout/skillsGHM.py --selftest

Where the skills live: loadout/skills/<theme>/<idea>/<idea>.<variant>/SKILL.md, the same shape as a piece
(loadout/kits/<group>/<thing>/<thing>.<variant>/). One idea can have several versions (variants), e.g. a quick
one and a deep one. A skill's name is <idea>-<variant>, or <idea> alone when the variant is `base`.
loadout/skills/README.md says what each theme is for.

Why not .claude/skills: every listed skill costs its name and description on every request
(.claude/skills/README.md: "Keep this set small"). Here a skill costs nothing until it is installed into a repo.

What install does: copies the variant folder (without its evals/, which only the skill's own tests read) to
<repo>/.claude/skills/<name>/, and writes the absolute path of this GithubMaster wherever a SKILL.md says {{GHM}},
so a skill can call GithubMaster's tools from any repo. Safe to run again: a changed skill replaces its copy.
A name or theme the catalogue does not have is refused before anything is written. Standard library only.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent              # loadout/
GHM = HERE.parent                                   # GithubMaster
CATALOGUE = HERE / "skills"
sys.path.insert(0, str(HERE / "kits" / "limit" / "skills" / "skills.cap"))
import skill_cap  # noqa: E402  (the body-size and tool-name rule every skill here must pass)

NAME_RULE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FIELDS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}


def skill_name(variant_folder: Path) -> str:
    """`skill-bet/skill-bet.sealed` -> skill-bet-sealed; `x/x.base` -> x."""
    idea, _, variant = variant_folder.name.partition(".")
    return idea if variant == "base" else f"{idea}-{variant}"


def header(skill_md: Path) -> dict:
    """The `---` block of a SKILL.md as flat key: value pairs (a value may be quoted, or folded with >-)."""
    text = skill_md.read_text(encoding="utf-8")
    found = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    fields, key = {}, None
    for line in (found.group(1).splitlines() if found else []):
        pair = re.match(r"^([a-z-]+):\s*(.*)$", line)
        if pair:
            key, value = pair.group(1), pair.group(2).strip()
            fields[key] = "" if value in (">", ">-", "|", "|-") else value.strip('"')
        elif key and line.startswith(" "):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def catalogue(theme: str = "") -> list[dict]:
    rows = []
    for skill_md in sorted(CATALOGUE.glob("*/*/*.*/SKILL.md")):
        folder = skill_md.parent
        if theme and folder.parents[1].name != theme:
            continue
        rows.append({"theme": folder.parents[1].name, "idea": folder.parent.name, "name": skill_name(folder),
                     "folder": folder, "fields": header(skill_md)})
    return rows


def faults(rows: list[dict]) -> list[str]:
    bad, seen = [], {}
    for row in rows:
        where, fields = row["folder"].relative_to(GHM).as_posix(), row["fields"]
        if not row["folder"].name.startswith(row["idea"] + "."):
            bad.append(f"{where}: a variant folder must be named {row['idea']}.<variant>")
        if fields.get("name") != row["name"]:
            bad.append(f"{where}: name: must be {row['name']} (from its folder), not {fields.get('name')!r}")
        if not NAME_RULE.match(row["name"]) or len(row["name"]) > 64:
            bad.append(f"{where}: {row['name']} is not kebab-case of at most 64 characters")
        description = fields.get("description", "")
        if not description or len(description) > 1024 or "<" in description or ">" in description:
            bad.append(f"{where}: description missing, over 1024 characters, or holds < or >")
        if set(fields) - FIELDS:
            bad.append(f"{where}: unknown header fields {sorted(set(fields) - FIELDS)}")
        if row["name"] in seen:
            bad.append(f"{where}: name {row['name']} is also {seen[row['name']]}")
        seen[row["name"]] = where
        _, problems = skill_cap.judge(row["folder"] / "SKILL.md")
        bad += [f"{where}: {problem}" for problem in problems]
    return bad


RUNS = re.compile(r"python3?[ \t]+(?:-\w+[ \t]+)*\S*?([\w.-]+\.py)(?:[ \t]+`?([a-z][\w-]*)`?(?=[\s`]|$))?")
PROSE = {"to", "and", "or", "on", "in", "with", "for", "from", "then", "first", "again", "once"}  # "run x.py to check"
GENERIC = {"install.py"}                            # every piece has one: sharing it says nothing about the job


def commands(text: str) -> set:
    """The (script, subcommand) pairs a SKILL.md runs, e.g. ("provenance_lint.py", "check"); "" when none.
    Known limit: a flag that takes a value (`-X utf8`, `--max 2 check`) hides the script or the subcommand."""
    return {(m.group(1), "" if m.group(2) in PROSE else m.group(2) or "") for m in RUNS.finditer(text)}


def overlap(rows: list[dict], most: int = 3) -> list[tuple]:
    """Skills of different ideas that run the same script and subcommand: the cheap first pass of a duplicate hunt.
    On 2026-12-04 both real duplicates found by reading ran the same command as the skill they copied, before
    they were merged away (skill-bet-card -> idea-card-write, stale-sweep-report -> provenance-note-check). A command shared by more than `most` ideas is a common entry point (benchGHM.py,
    presetGHM.py apply), not a sign of one job done twice, and is left out. A hit is a pair to read, not a verdict."""
    ideas: dict = {}
    for row in rows:
        for cmd in commands((row["folder"] / "SKILL.md").read_text(encoding="utf-8")):
            if cmd[0] not in GENERIC:
                ideas.setdefault(cmd, {}).setdefault(row["idea"], []).append(row["name"])
    return sorted((cmd, sorted(n for names in by.values() for n in names))
                  for cmd, by in ideas.items() if 1 < len(by) <= most)


def choose(wanted: list[str], every: bool) -> list[dict]:
    rows = catalogue()
    if every:
        return rows
    themes, names = {row["theme"] for row in rows}, {row["name"] for row in rows}
    unknown = [want for want in wanted if want not in themes | names]
    if unknown or not wanted:
        raise SystemExit("REFUSED: not a skill or theme here: " + (", ".join(unknown) or "(none named)")
                         + ". `skillsGHM.py list` shows them.")
    return [row for row in rows if row["theme"] in wanted or row["name"] in wanted]


def install(repo: Path, rows: list[dict]) -> list[str]:
    for row in rows:
        target = Path(repo).resolve() / ".claude" / "skills" / row["name"]
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(row["folder"], target, ignore=shutil.ignore_patterns("evals", "__pycache__"))
        for page in target.rglob("*.md"):
            text = page.read_text(encoding="utf-8")
            if "{{GHM}}" in text:
                page.write_text(text.replace("{{GHM}}", GHM.as_posix()), encoding="utf-8")
    return [row["name"] for row in rows]


def selftest() -> int:
    import tempfile
    bad, rows = [], catalogue()
    bad += ["the catalogue is empty"] * (not rows)
    bad += faults(rows)
    bad += ["skill_name: base variant keeps the idea's name"] * (skill_name(Path("a-b/a-b.base")) != "a-b")
    bad += ["skill_name: a variant is joined with a hyphen"] * (skill_name(Path("a-b/a-b.deep")) != "a-b-deep")
    if rows:
        repo = Path(tempfile.mkdtemp())
        made = install(repo, rows[:1])
        copy = repo / ".claude" / "skills" / made[0]
        bad += ["install: SKILL.md not copied"] * (not (copy / "SKILL.md").is_file())
        bad += ["install: evals/ copied into the repo"] * (copy / "evals").exists()
        bad += ["install: {{GHM}} left in a page"] * any("{{GHM}}" in p.read_text(encoding="utf-8") for p in copy.rglob("*.md"))
        install(repo, rows[:1])
        bad += ["install: not safe to run twice"] * (not (copy / "SKILL.md").is_file())
    planted = Path(tempfile.mkdtemp())             # two ideas share `lint.py check`; four share `bench.py`
    fake = []
    for idea, body in [("a", "python3 -B x/lint.py check n.md\npython bench.py"), ("b", "python x/lint.py check m.md"),
                       ("c", "python bench.py"), ("d", "python bench.py"), ("e", "python bench.py\npython p/install.py")]:
        (planted / idea).mkdir()
        (planted / idea / "SKILL.md").write_text(body, encoding="utf-8")
        fake.append({"idea": idea, "name": idea, "folder": planted / idea})
    fake.append({"idea": "a", "name": "a-deep", "folder": planted / "a"})   # a variant of the same idea is not a pair
    found = overlap(fake)
    bad += ["commands: prose or a backticked subcommand read wrong"] * (
        commands("run python x/a.py to check") != {("a.py", "")} or commands("python3 x/a.py `check`") != {("a.py", "check")})
    bad += [f"overlap: wanted only lint.py check shared by a and b, got {found}"] * (
        found != [(("lint.py", "check"), ["a", "a-deep", "b"])])
    try:
        choose(["no-such-skill"], False)
        bad.append("an unknown name was accepted")
    except SystemExit:
        pass
    print("\n".join(bad) or f"selftest: ok ({len(rows)} skills)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    if argv[0] == "list":
        theme = argv[argv.index("--theme") + 1] if "--theme" in argv else ""
        for row in catalogue(theme):
            print(f"{row['theme']:<12} {row['name']:<34} {row['fields'].get('description', '')[:90]}")
        return 0
    if argv[0] == "check":
        bad = faults(catalogue())
        print("\n".join(bad) or f"check: ok ({len(catalogue())} skills)")
        return 1 if bad else 0
    if argv[0] == "overlap":
        given = argv[argv.index("--max") + 1:argv.index("--max") + 2] if "--max" in argv else ["3"]
        if not given or not given[0].isdigit() or int(given[0]) < 2:
            print("REFUSED: --max takes a whole number of at least 2")
            return 2
        most = int(given[0])
        found = overlap(catalogue(), most)
        for (script, sub), names in found:
            print(f"{(script + ' ' + sub).strip():<32} {', '.join(names)}")
        print(f"overlap: {len(found)} commands run by 2 to {most} ideas; read each pair before merging (a hit is not a verdict)")
        return 0
    if argv[0] == "install" and len(argv) >= 2:
        names = install(Path(argv[1]), choose(argv[2:], "--all" in argv))
        print(f"installed {len(names)} into {Path(argv[1]).resolve() / '.claude' / 'skills'}: " + ", ".join(names))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
