"""skillsGHM - the skill catalogue of GithubMaster: list it, check it, and install chosen skills into a repo.

    python <GithubMaster>/loadout/skillsGHM.py list [--theme <theme>]          every skill: theme, name, one line
    python <GithubMaster>/loadout/skillsGHM.py check                           every SKILL.md valid; exit 1 names each fault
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
so a skill can call GithubMaster's tools from any repo. Installed into GithubMaster itself (any clone or worktree of
it), {{GHM}} becomes `.` instead: an absolute path would hold the one checkout it was installed from, and a session
runs from the repo's root. `disable-model-invocation: true` in the header keeps a skill out of the model's listing
(0 bytes at start; the owner types /<name>). Safe to run again: a changed skill replaces its copy, and a copy that
differs from it (an old one, or one written by hand) is moved to <repo>/.claude/skills-kept/, never deleted.
A name or theme the catalogue does not have is refused before anything is written. Standard library only.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent              # loadout/
GHM = HERE.parent                                   # GithubMaster
CATALOGUE = HERE / "skills"
sys.dont_write_bytecode = True     # it loads skill_cap.py, and must leave no cache among the code, even when run without -B
sys.path.insert(0, str(HERE / "kits" / "limit" / "skills" / "skills.cap"))
sys.path.append(str(CATALOGUE / "forge" / "skill-dupe-check"))
import skill_cap  # noqa: E402  (the body-size and tool-name rule every skill here must pass)
import skill_pairs  # noqa: E402  (near-twin skills, by the words of their descriptions)

NAME_RULE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FIELDS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility", "disable-model-invocation"}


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


def twins(rows: list[dict]) -> list[str]:
    """Pairs of ideas that describe themselves in nearly the same words. Advice: `check` names them and still passes."""
    items = [(row["name"], row["fields"].get("description", ""), row["folder"] / "SKILL.md") for row in rows]
    return [f"near-twins {score:.2f}: {a[0]} ~ {b[0]} (one skill with variants, or say how they differ)"
            for score, a, b in skill_pairs.pairs(items, 0.30)]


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


def is_ghm(repo: Path) -> bool:
    """A clone or worktree of GithubMaster: it holds this file at the same place."""
    return (Path(repo).resolve() / "loadout" / "skillsGHM.py").is_file()


def contents(folder: Path) -> dict:
    """A skill folder as {path: bytes}, line ends alike (git on Windows may check a copy out with CRLF)."""
    return {p.relative_to(folder).as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
            for p in sorted(folder.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def set_aside(repo: Path, target: Path, old: dict) -> Path:
    """Move a copy that differs out of the way, never delete it: someone may have written it by hand. It goes beside
    .claude/skills, where nothing lists it, under its own hash, so the same content is kept once."""
    digest = hashlib.sha256(repr(sorted(old.items())).encode()).hexdigest()[:8]
    kept = repo / ".claude" / "skills-kept" / f"{target.name}.{digest}"
    if kept.exists():
        shutil.rmtree(target)
    else:
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(target, kept)
    return kept


def install(repo: Path, rows: list[dict]) -> list[str]:
    home = "." if is_ghm(repo) else GHM.as_posix()
    repo = Path(repo).resolve()
    for row in rows:
        target = repo / ".claude" / "skills" / row["name"]
        with tempfile.TemporaryDirectory() as tmp:
            new = Path(tmp) / row["name"]
            shutil.copytree(row["folder"], new, ignore=shutil.ignore_patterns("evals", "__pycache__"))
            for page in new.rglob("*.md"):
                text = page.read_text(encoding="utf-8")
                if "{{GHM}}" in text:
                    page.write_text(text.replace("{{GHM}}", home), encoding="utf-8", newline="\n")
            if target.exists():
                old = contents(target)
                if old == contents(new):
                    continue
                print(f"{row['name']}: the copy that was there differs; kept in {set_aside(repo, target, old).as_posix()}")
            shutil.copytree(new, target)
    return [row["name"] for row in rows]


def selftest() -> int:
    import contextlib
    import io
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
        ghm_rows = [row for row in rows if "{{GHM}}" in (row["folder"] / "SKILL.md").read_text(encoding="utf-8")][:1]
        if ghm_rows:
            (repo / "loadout").mkdir()
            (repo / "loadout" / "skillsGHM.py").write_text("", encoding="utf-8")
            text = (repo / ".claude" / "skills" / install(repo, ghm_rows)[0] / "SKILL.md").read_text(encoding="utf-8")
            bad += ["install into GithubMaster: {{GHM}} not made relative (./)"] * ("./" not in text or GHM.as_posix() in text)
    if rows:
        copy = repo / ".claude" / "skills" / rows[0]["name"]
        (copy / "mine.txt").write_text("my own", encoding="utf-8")
        install(repo, rows[:1])
        kept = list((repo / ".claude" / "skills-kept").glob("*/mine.txt"))
        bad += ["install: a hand-written file in a same-named skill is gone"] * (len(kept) != 1)
        bad += ["install: the skill was not replaced"] * (copy / "mine.txt").exists()
        before = len(list((repo / ".claude" / "skills-kept").iterdir()))
        page = copy / "SKILL.md"
        page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
        install(repo, rows[:1])
        bad += ["install: a CRLF checkout of the same skill counted as edited"] * (
            len(list((repo / ".claude" / "skills-kept").iterdir())) != before)
    said = io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
        codes = [main(["list", "--theme"]), main(["list", "--theme", "no-such-theme"])]
    bad += [f"list --theme with none or a wrong one: rc {codes}"] * (codes != [2, 2])
    twin = [{"name": n, "folder": Path(f"x/{n}/{n}.base"), "fields": {"description": "write the session handoff with done left watch"}}
            for n in ("handoff", "endnote")]
    bad += [f"twins are not named: {twins(twin)}"] * (len(twins(twin)) != 1)
    bad += ["header: disable-model-invocation is refused"] * ("disable-model-invocation" not in FIELDS)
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
        theme = ""
        if "--theme" in argv:
            themes = sorted({row["theme"] for row in catalogue()})
            theme = "".join(argv[argv.index("--theme") + 1:][:1])
            if theme not in themes:
                print("REFUSED: --theme takes one of " + ", ".join(themes), file=sys.stderr)
                return 2
        for row in catalogue(theme):
            print(f"{row['theme']:<12} {row['name']:<34} {row['fields'].get('description', '')[:90]}")
        return 0
    if argv[0] == "check":
        rows = catalogue()
        bad = faults(rows)
        print("\n".join(twins(rows) + (bad or [f"check: ok ({len(rows)} skills)"])))
        return 1 if bad else 0
    if argv[0] == "install" and len(argv) >= 2:
        names = install(Path(argv[1]), choose(argv[2:], "--all" in argv))
        print(f"installed {len(names)} into {Path(argv[1]).resolve() / '.claude' / 'skills'}: " + ", ".join(names))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
