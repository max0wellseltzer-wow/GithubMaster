"""obsidian.base, plus dashboards: live tables over the header block of the repo's notes.

    python "<GithubMaster>/loadout/kits/remember/obsidian/obsidian.base+dash/install.py" <repo> --templates <dir> --new-notes <dir>
                                                                       [--hide <dir> ...] [--dest <dir>]
    python install.py --selftest

Installs obsidian.base first, then writes three Bases files into <dest> (default `dash`). Bases is an
Obsidian core plugin, so nothing has to be installed by hand; the kit switches it on. A dashboard already
there is left alone, so Max's edits survive.

  Waiting on <owner>.base   every note whose header says `waiting_on: <owner>`: what this PC's owner is called
                        (settings_merge.owner), in small letters in the header. A session that needs a decision
                        writes that line in its handoff; the owner sees every open question in one table,
                        answers in the note's `answer:` field, and the next session reads it.
  Memory.base           notes by type; a view of the ones past their `stale_after` date; a view of the
                        ones nobody has verified.
  Recent.base           every note changed in the last week, newest first.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

OWNER = settings_merge.owner()
DASHBOARDS = {
    f"Waiting on {OWNER}.base": f"""filters:
  and:
    - 'waiting_on == "{OWNER.lower()}"'
views:
  - type: table
    name: "Open questions"
    filters:
      and:
        - '!answer'
    order:
      - file.name
      - note.question
      - note.date
      - file.folder
  - type: table
    name: "Answered"
    filters:
      and:
        - answer
    order:
      - file.name
      - note.question
      - note.answer
""",
    "Memory.base": """filters:
  and:
    - type
views:
  - type: table
    name: "By type"
    groupBy:
      property: note.type
      direction: ASC
    order:
      - file.name
      - note.date
      - note.status
      - note.stale_after
      - note.replaces
  - type: table
    name: "Stale"
    filters:
      and:
        - stale_after
        - 'date(stale_after) < today()'
    order:
      - file.name
      - note.type
      - note.stale_after
  - type: table
    name: "Not verified"
    filters:
      and:
        - '!verified'
    order:
      - file.name
      - note.type
      - note.generated
""",
    "Recent.base": """filters:
  and:
    - 'file.ext == "md"'
    - 'file.mtime > now() - "1 week"'
views:
  - type: table
    name: "Changed this week"
    order:
      - file.name
      - note.type
      - file.mtime
      - file.folder
""",
}


def base():
    spec = importlib.util.spec_from_file_location("obsidian_base", settings_merge.find_piece("obsidian.base") / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ABOUT = [
    "",
    "Dashboards in `{dest}/` (live tables {owner} reads in Obsidian; a session never edits them):",
    "- `Waiting on {owner}`: every note with `waiting_on: {key}`. A question only {owner} can answer goes there: "
    "`python .claude/hooks/memory.py add working \"<title>\" --ask \"<question>\"`. They fill in `answer:`; "
    "the next session is shown it at start. Until then, do not decide it yourself.",
    "- `Memory`: the memory notes by type, the ones past their `stale_after` date, the ones nobody verified.",
    "- `Recent`: every note changed in the last week.",
]


def install(repo: Path, templates: str, new_notes: str, hide: list, dest: str = "dash", purpose: str = "") -> None:
    repo = Path(repo).resolve()
    base().install(repo, templates, new_notes, hide, purpose)
    vault = repo / "VAULT.md"            # said once: a vault that has these lines keeps them as they were written
    if "Dashboards in `" not in (vault.read_text(encoding="utf-8") if vault.is_file() else ""):
        said = {"{dest}": dest.rstrip("/"), "{owner}": OWNER, "{key}": OWNER.lower()}
        settings_merge.append_lines(vault, [re.sub(r"\{\w+\}", lambda found: said[found.group()], line) for line in ABOUT[1:]], repo=repo)
    plugins = repo / ".obsidian" / "core-plugins.json"
    switches = json.loads(plugins.read_text(encoding="utf-8"))
    if "bases" not in switches:                      # add only: a switch Max set is kept
        switches["bases"] = True
        plugins.write_text(json.dumps(switches, indent=2) + "\n", encoding="utf-8")
    folder = repo / dest
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in DASHBOARDS.items():
        if not (folder / name).exists():
            (folder / name).write_text(text, encoding="utf-8", newline="\n")
    settings_merge.allow_new(repo, [dest.rstrip("/") + "/*"], "obsidian.base+dash")



def selftest() -> int:
    """Installed into a throwaway git repo: obsidian.base under it, the three dashboards, the Bases plugin on, one
    Dashboards paragraph in VAULT.md, a second install changes nothing; an edited dashboard and a plugin Max
    switched off are kept."""
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        install(repo, "tpl", "notes", [], "board")
        for name, text in DASHBOARDS.items():
            have = (repo / "board" / name).read_text(encoding="utf-8") if (repo / "board" / name).is_file() else ""
            bad += [f"{name} was not written as the kit has it"] * (have != text)
        bad += ["obsidian.base was not installed first"] * (not (repo / ".obsidian/app.json").is_file())
        bad += ["the Bases plugin is not on"] * (json.loads((repo / ".obsidian/core-plugins.json").read_text(encoding="utf-8")).get("bases") is not True)
        vault = (repo / "VAULT.md").read_text(encoding="utf-8")
        bad += ["VAULT.md does not name the dashboards folder once"] * (vault.count("Dashboards in `board/`") != 1)
        bad += ["board/* is not in config/allowed-new.txt"] * ("board/*" not in (repo / "config/allowed-new.txt").read_text(encoding="utf-8"))
        before = tree(repo)
        install(repo, "tpl", "notes", [], "board")
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        (repo / "board" / "Recent.base").write_text("# Max's view\n", encoding="utf-8")
        plugins = repo / ".obsidian/core-plugins.json"
        plugins.write_text(json.dumps({**json.loads(plugins.read_text(encoding="utf-8")), "bases": False}), encoding="utf-8")
        install(repo, "tpl", "notes", [], "board")
        bad += ["an edited dashboard was overwritten"] * ((repo / "board" / "Recent.base").read_text(encoding="utf-8") != "# Max's view\n")
        bad += ["the Bases plugin Max switched off was switched on"] * (json.loads(plugins.read_text(encoding="utf-8")).get("bases") is not False)
    for item in bad:
        print("  " + item)
    print("OBSIDIAN.BASE+DASH FAILED" if bad else "OBSIDIAN.BASE+DASH OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--new-notes", required=True)
    ap.add_argument("--hide", action="append", default=[])
    ap.add_argument("--dest", default="dash")
    ap.add_argument("--purpose", default="", help="one sentence: what this vault is for")
    a = ap.parse_args()
    install(a.repo, a.templates, a.new_notes, a.hide, a.dest, a.purpose)
    print("obsidian.base+dash installed")
