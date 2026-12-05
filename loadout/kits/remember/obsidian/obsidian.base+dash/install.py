"""obsidian.base, plus dashboards: live tables over the header block of the repo's notes.

    python "<GithubMaster>/loadout/kits/remember/obsidian/obsidian.base+dash/install.py" <repo> --templates <dir> --new-notes <dir>
                                                                       [--hide <dir> ...] [--dest <dir>]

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
    repo = settings_merge.repo_folder(repo).resolve()
    base().install(repo, templates, new_notes, hide, purpose)
    vault = repo / "VAULT.md"            # said once: a vault that has these lines keeps them as they were written
    if "Dashboards in `" not in (vault.read_text(encoding="utf-8") if vault.is_file() else ""):
        said = {"{dest}": dest.rstrip("/"), "{owner}": OWNER, "{key}": OWNER.lower()}
        settings_merge.append_lines(vault, [re.sub(r"\{\w+\}", lambda found: said[found.group()], line) for line in ABOUT[1:]])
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



def _snap(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def selftest() -> int:
    import tempfile
    want = sorted([".claude/hooks/vault_about.py", ".claude/settings.json", ".gitignore", ".obsidian/app.json",
                   ".obsidian/core-plugins.json", ".obsidian/templates.json", "VAULT.md", "config/allowed-new.txt",
                   f"dash/Waiting on {OWNER}.base", "dash/Memory.base", "dash/Recent.base"])
    with tempfile.TemporaryDirectory() as t:
        base()._refused(lambda r: install(r, "tpl", "notes", []), t)
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo, "tpl", "notes", [])
        first = _snap(repo)
        assert sorted(first) == want, sorted(first)
        for name, text in DASHBOARDS.items():
            assert first[f"dash/{name}"] == text.encode(), name
        base_dir = settings_merge.find_piece("obsidian.base")
        assert first[".claude/hooks/vault_about.py"] == (base_dir / "vault_about.py").read_bytes()
        assert json.loads(first[".obsidian/core-plugins.json"])["bases"] is True
        assert b"Dashboards in `dash/`" in first["VAULT.md"]
        events = json.loads(first[".claude/settings.json"])["hooks"]
        assert {k: len(v) for k, v in events.items()} == {"SessionStart": 1}, events
        install(repo, "tpl", "notes", [])
        assert _snap(repo) == first, "the second run changed something"
    print("selftest ok")
    return 0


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
